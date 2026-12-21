package store

import (
	"context"
	"errors"

	"github.com/jackc/pgx/v5"

	"github.com/revan1010/reminx/backend/internal/engine"
)

// BankData is the input for bank estimates (M4c) in one corridor.
type BankData struct {
	SourceCurrency      string
	DestinationCurrency string
	Banks               []engine.BankFee // with their send-fee tiers
}

// BankData reads the static bank fee rows (and tiers) of one corridor.
func (s *Store) BankData(ctx context.Context, corridor string) (*BankData, error) {
	d := &BankData{}
	var corridorID int64
	err := s.pool.QueryRow(ctx, `SELECT id, source_currency, destination_currency FROM corridors WHERE code = $1`, corridor).
		Scan(&corridorID, &d.SourceCurrency, &d.DestinationCurrency)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, ErrUnknownCorridor
	}
	if err != nil {
		return nil, err
	}

	if d.Banks, err = collect(ctx, s, `
		SELECT id, method_id, bank, product, name, payout_currency,
		       send_fee_min::text, send_fee_typ::text, send_fee_max::text,
		       receive_fee_min::text, receive_fee_typ::text, receive_fee_max::text,
		       swift_fee_min::text, swift_fee_typ::text, swift_fee_max::text,
		       spread_pct_min::text, spread_pct_typ::text, spread_pct_max::text,
		       min_amount_usd::text, max_amount_usd::text, speed, fx_note, source, checked_on
		  FROM bank_fees WHERE corridor_id = $1
		 ORDER BY method_id`,
		func(r pgx.CollectableRow) (engine.BankFee, error) {
			var b engine.BankFee
			var sMin, sTyp, sMax, wMin, wTyp, wMax *string
			err := r.Scan(&b.ID, &b.MethodID, &b.Bank, &b.Product, &b.Name, &b.PayoutCurrency,
				&sMin, &sTyp, &sMax,
				&b.ReceiveFee.Min, &b.ReceiveFee.Typ, &b.ReceiveFee.Max,
				&wMin, &wTyp, &wMax,
				&b.SpreadPct.Min, &b.SpreadPct.Typ, &b.SpreadPct.Max,
				&b.MinAmount, &b.MaxAmount, &b.Speed, &b.FXNote, &b.Source, &b.CheckedOn)
			b.SendFee = optRange(sMin, sTyp, sMax)
			b.SwiftFee = optRange(wMin, wTyp, wMax)
			return b, err
		}, corridorID); err != nil {
		return nil, err
	}

	type tierRow struct {
		bankID int64
		tier   engine.BankTier
	}
	tiers, err := collect(ctx, s, `
		SELECT t.bank_fee_id, t.id, t.max_amount_usd::text, t.fee_min::text, t.fee_typ::text, t.fee_max::text
		  FROM bank_send_fee_tiers t JOIN bank_fees b ON b.id = t.bank_fee_id
		 WHERE b.corridor_id = $1
		 ORDER BY t.bank_fee_id, t.max_amount_usd`,
		func(r pgx.CollectableRow) (tierRow, error) {
			var x tierRow
			err := r.Scan(&x.bankID, &x.tier.ID, &x.tier.MaxAmount, &x.tier.Fee.Min, &x.tier.Fee.Typ, &x.tier.Fee.Max)
			return x, err
		}, corridorID)
	if err != nil {
		return nil, err
	}
	for _, t := range tiers {
		for i := range d.Banks {
			if d.Banks[i].ID == t.bankID {
				d.Banks[i].Tiers = append(d.Banks[i].Tiers, t.tier)
			}
		}
	}
	return d, nil
}

// optRange returns nil unless all three values are set.
func optRange(min, typ, max *string) *engine.FeeRange {
	if min == nil || typ == nil || max == nil {
		return nil
	}
	return &engine.FeeRange{Min: *min, Typ: *typ, Max: *max}
}
