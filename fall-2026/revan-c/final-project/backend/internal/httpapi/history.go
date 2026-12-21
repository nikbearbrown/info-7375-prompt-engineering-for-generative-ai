package httpapi

import (
	"context"
	"errors"
	"net/http"
	"regexp"
	"strings"
	"time"

	"github.com/revan1010/reminx/backend/internal/store"
)

const (
	// maxHistoryRange is the longest time range of one history request.
	maxHistoryRange = 31 * 24 * time.Hour
	// defaultHistoryRange is used when "from" is not given.
	defaultHistoryRange = 24 * time.Hour
)

// Variant keys are printable ASCII, for example "wise_v3:BANK_TRANSFER>BANK_TRANSFER".
var reVariant = regexp.MustCompile(`^[\x20-\x7E]{1,200}$`)

type historyPage struct {
	From time.Time `json:"from"`
	To   time.Time `json:"to"`
	quotePage
}

// quoteHistory serves GET /v1/quotes/history: stored quotes for one corridor
// and amount in [from, to), newest first.
func (a *api) quoteHistory(w http.ResponseWriter, r *http.Request) {
	q := newQuery(r.URL.RawQuery, "corridor", "amount", "basis", "provider", "variant",
		"pay_in", "pay_out", "from", "to", "limit", "cursor")
	now := a.now().UTC()
	f := store.HistoryFilter{
		Corridor: q.match("corridor", true, reCorridor, strings.ToUpper, "use a code like US-IN"),
		Amount:   q.match("amount", true, reAmount, nil, "use a positive decimal like 100 or 100.50"),
		Basis:    q.oneOf("basis", "sender_total", "send_principal"),
		Provider: q.match("provider", false, reSlug, strings.ToLower, "use a provider slug like wise"),
		Variant:  q.match("variant", false, reVariant, nil, "use a variant from /v1/quotes"),
		PayIn:    q.match("pay_in", false, reCode, strings.ToUpper, "use a method code like BANK_TRANSFER"),
		PayOut:   q.match("pay_out", false, reCode, strings.ToUpper, "use a method code like BANK_TRANSFER"),
		Limit:    q.limit(),
	}
	if f.Amount != "" && strings.Trim(f.Amount, "0.") == "" {
		q.fail(badParam("parameter \"amount\" must be greater than 0"))
	}

	to, ok := q.timeParam("to")
	if !ok {
		to = now
	}
	from, ok := q.timeParam("from")
	if !ok {
		from = to.Add(-defaultHistoryRange)
	}
	switch {
	case !from.Before(to):
		q.fail(badParam("parameter \"from\" must be before \"to\""))
	case to.Sub(from) > maxHistoryRange:
		q.fail(badParam("the time range must be 31 days or less"))
	}
	f.From, f.To = from, to

	var cur store.HistoryCursor
	if q.cursor(&cur) {
		if cur.ObservedAt.IsZero() || cur.ID < 1 {
			q.fail(badParam("parameter \"cursor\" is not valid"))
		}
		f.After = &cur
	}
	if q.err != nil {
		writeError(w, r, http.StatusBadRequest, "invalid_parameter", q.err.Error())
		return
	}

	pageSize := f.Limit
	f.Limit = pageSize + 1

	ctx, cancel := context.WithTimeout(r.Context(), queryTimeout)
	defer cancel()
	rows, err := a.db.QuoteHistory(ctx, f)
	if errors.Is(err, store.ErrUnknownCorridor) {
		writeError(w, r, http.StatusNotFound, "unknown_corridor", "corridor not found; see /v1/corridors")
		return
	}
	if err != nil {
		a.dbError(w, r, err)
		return
	}

	page := historyPage{From: from, To: to, quotePage: quotePage{CheckedAt: now, StaleAfterHours: staleAfter.Hours(), Data: []quoteJSON{}}}
	if len(rows) > pageSize {
		rows = rows[:pageSize]
		last := rows[len(rows)-1]
		next := encodeCursor(store.HistoryCursor{ObservedAt: last.ObservedAt, ID: last.ID})
		page.NextCursor = &next
	}
	for _, row := range rows {
		page.Data = append(page.Data, toQuoteJSON(row, now))
	}
	writeJSON(w, http.StatusOK, page)
}
