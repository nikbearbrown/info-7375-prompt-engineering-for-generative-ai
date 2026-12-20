package httpapi

import (
	"encoding/base64"
	"encoding/json"
	"fmt"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"time"
)

const (
	defaultPageSize = 50
	maxPageSize     = 200
)

var (
	reCorridor = regexp.MustCompile(`^[A-Z]{2}-[A-Z]{2}$`)
	reAmount   = regexp.MustCompile(`^[0-9]{1,12}(\.[0-9]{1,8})?$`)
	reSlug     = regexp.MustCompile(`^[a-z0-9_]{1,40}$`)
	reCode     = regexp.MustCompile(`^[A-Za-z0-9_]{1,40}$`)
)

// paramError is a client error in a query parameter. The message never
// repeats the raw value.
type paramError struct{ msg string }

func (e paramError) Error() string { return e.msg }

func badParam(format string, a ...any) error { return paramError{fmt.Sprintf(format, a...)} }

// query reads and checks query parameters. Unknown or repeated parameters are errors,
// so a typing error (for example "corridoor") does not silently return all data.
type query struct {
	v   url.Values
	err error
}

// newQuery parses rawQuery (r.URL.RawQuery). A query that does not parse is an
// error: Go drops bad pairs (for example with ";"), which would remove a filter.
func newQuery(rawQuery string, allowed ...string) *query {
	raw, err := url.ParseQuery(rawQuery)
	q := &query{v: raw}
	if err != nil {
		q.fail(badParam("the query string is not valid"))
	}
	ok := map[string]bool{}
	for _, a := range allowed {
		ok[a] = true
	}
	for k, vals := range raw {
		switch {
		case !ok[k]:
			q.fail(badParam("unknown parameter %q", truncate(k, 40)))
		case len(vals) > 1:
			q.fail(badParam("parameter %q is given more than once", k))
		}
	}
	return q
}

func (q *query) fail(err error) {
	if q.err == nil {
		q.err = err
	}
}

func (q *query) get(name string) string { return strings.TrimSpace(q.v.Get(name)) }

// match returns the parameter if it matches re (after transform), else records an error.
func (q *query) match(name string, required bool, re *regexp.Regexp, transform func(string) string, hint string) string {
	s := q.get(name)
	if s == "" {
		if required {
			q.fail(badParam("parameter %q is required", name))
		}
		return ""
	}
	if transform != nil {
		s = transform(s)
	}
	if !re.MatchString(s) {
		q.fail(badParam("parameter %q is not valid: %s", name, hint))
		return ""
	}
	return s
}

func (q *query) oneOf(name string, allowed ...string) string {
	s := q.get(name)
	if s == "" {
		return ""
	}
	for _, a := range allowed {
		if s == a {
			return s
		}
	}
	q.fail(badParam("parameter %q must be one of: %s", name, strings.Join(allowed, ", ")))
	return ""
}

func (q *query) limit() int {
	s := q.get("limit")
	if s == "" {
		return defaultPageSize
	}
	n, err := strconv.Atoi(s)
	if err != nil || n < 1 || n > maxPageSize {
		q.fail(badParam("parameter \"limit\" must be a number from 1 to %d", maxPageSize))
		return defaultPageSize
	}
	return n
}

// cursor decodes an opaque page cursor into dst.
func (q *query) cursor(dst any) bool {
	s := q.get("cursor")
	if s == "" {
		return false
	}
	b, err := base64.RawURLEncoding.DecodeString(s)
	if err != nil || len(b) > 512 || json.Unmarshal(b, dst) != nil {
		q.fail(badParam("parameter \"cursor\" is not valid"))
		return false
	}
	return true
}

func encodeCursor(v any) string {
	b, _ := json.Marshal(v)
	return base64.RawURLEncoding.EncodeToString(b)
}

func truncate(s string, n int) string {
	if len(s) > n {
		return s[:n]
	}
	return s
}

// timeParam reads an RFC 3339 time (for example 2026-12-16T12:00:00Z).
func (q *query) timeParam(name string) (time.Time, bool) {
	s := q.get(name)
	if s == "" {
		return time.Time{}, false
	}
	t, err := time.Parse(time.RFC3339Nano, s)
	if err != nil {
		q.fail(badParam("parameter %q must be an RFC 3339 time, like 2026-12-16T12:00:00Z", name))
		return time.Time{}, false
	}
	return t.UTC(), true
}
