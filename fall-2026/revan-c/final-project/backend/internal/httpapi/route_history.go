package httpapi

import (
	"context"
	"errors"
	"net/http"
	"strings"
	"time"

	"github.com/revan1010/reminx/backend/internal/engine"
	"github.com/revan1010/reminx/backend/internal/store"
)

type routePoint struct {
	RouteID         string    `json:"route_id"`
	AsOf            time.Time `json:"as_of"`
	RecipientAmount string    `json:"recipient_amount"`
	SenderTotal     string    `json:"sender_total"`
}

type routeHistoryResponse struct {
	From     time.Time    `json:"from"`
	To       time.Time    `json:"to"`
	Currency string       `json:"currency"`
	Data     []routePoint `json:"data"`
}

func (a *api) routeHistory(w http.ResponseWriter, r *http.Request) {
	q := newQuery(r.URL.RawQuery, "corridor", "amount", "from", "to")
	corridor := q.match("corridor", true, reCorridor, strings.ToUpper, "use a code like US-IN")
	amount := q.match("amount", true, reAmount, nil, "use a positive decimal like 100")
	if strings.Trim(amount, "0.") == "" {
		q.fail(badParam("amount must be positive"))
	}
	to, ok := q.timeParam("to")
	if !ok {
		to = a.now().UTC()
	}
	from, ok := q.timeParam("from")
	if !ok {
		from = to.Add(-24 * time.Hour)
	}
	if !from.Before(to) || to.Sub(from) > 7*24*time.Hour {
		q.fail(badParam("use a positive time range of at most 7 days"))
	}
	if q.err != nil {
		writeError(w, r, 400, "invalid_parameter", q.err.Error())
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), queryTimeout)
	defer cancel()
	// Include earlier supporting observations for the first partial hour and
	// the primary-vs-fallback selection window. Stablecoin bids stay in range.
	h, err := a.db.RouteObservations(ctx, corridor, from.Add(-staleAfter-refWindow), to)
	if errors.Is(err, store.ErrUnknownCorridor) {
		writeError(w, r, 404, "unknown_corridor", "corridor not found; see /v1/corridors")
		return
	}
	if err != nil {
		a.dbError(w, r, err)
		return
	}
	res := routeHistoryResponse{From: from, To: to, Currency: h.Settings.Currency, Data: []routePoint{}}
	h.HourlyRoutes(amount, from, to, staleAfter, refWindow, func(at time.Time, out engine.RouteOutput) {
		for _, rt := range out.Routes {
			res.Data = append(res.Data, routePoint{rt.RouteID, at, rt.RecipientAmount, rt.SenderTotal})
			// Keep chain identities stable even when the cheapest network changes.
			for _, alt := range rt.Alternatives {
				res.Data = append(res.Data, routePoint{alt.RouteID, at, alt.RecipientAmount, rt.SenderTotal})
			}
		}
	})
	writeJSON(w, 200, res)
}
