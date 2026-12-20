import type { ChatComparison, ChatHistory, Payment } from "@/lib/chat";
import { chainName, flagText, formatDelivery, formatMoney, formatRate, formatUtcDateTime, methodText, venueName } from "@/lib/format";
import { Mark } from "./Mark";
import styles from "./PaymentPaths.module.css";

export function paymentName(row: Payment) {
  return "asset" in row ? row.asset : "provider_name" in row ? row.provider_name : row.name;
}

export function payIn(row: Extract<Payment,{provider_name:string}>) {
  return methodText(row.pay_in_method === "AC" ? row.pay_in : row.pay_in_method || row.pay_in);
}

type Step = [string, string, string?, string?];

export function FeeDate({date,checked}: {date:string|null;checked:string}) {
  const old = !date || !Number.isFinite(Date.parse(date)) || Date.parse(checked)-Date.parse(date)>90*86400000;
  return <small className={old ? styles.warning : undefined}>
    {old && "Fees may have changed · "}{date ? "Oldest fee check " + date : "Fee date unknown"}
  </small>;
}

function Recipient({row,currency}:{row:Payment;currency:string}) {
  const dcx = currency==="INR" && "offramp" in row && row.offramp==="coindcx";
  const bank = currency==="INR" && "provider_name" in row && row.pay_out==="bank_deposit";
  const wu = bank && row.provider_name==="Western Union";
  const wise = bank && row.provider_name==="Wise";
  const upi = wu && row.payout_service==="UPI";
  const items: Step[] = dcx ? [
    ["INR withdrawal","CoinDCX account holder"],
    ["Identity verification","Required"],
    ["Bank account","Holder’s registered, verified account"],
    ["Crypto deposit","Transfer details required"],
    ["Separate wallet","Unverified"],
    ["Direct payment to another person","Unverified"],
  ] : wu || wise ? [
    ["Delivery",upi ? "UPI" : "Bank deposit"],
    ["Recipient name","Required"],
    ...(upi ? [["UPI ID","Required"]] as Step[] :
      [["Account number and IFSC","Required"]] as Step[]),
    ...(wu ? [["Transfer purpose","Required"]] as Step[] : []),
    ["Additional identity checks","Confirm with provider"],
  ] : [
    ["Payout currency",currency],
    ["Delivery method","provider_name" in row ? methodText(row.pay_out) : "Unverified"],
    ["Recipient account","Unverified"],["Identity checks","Unverified"],
    ["Confirm before sending","asset" in row ? venueName(row.offramp) : paymentName(row)],
  ];
  const links = dcx ? [
    ["Withdrawal rules","https://support.coindcx.com/articles/how-do-i-withdraw/how-do-i-withdraw-inr-using-the-coindcx-app/6a71b7ac8bb8b9f5c9e484d0"],
    ["Verification","https://support.coindcx.com/articles/unable-to-withdraw-inr/why-is-my-inr-withdrawal-button-disabled/6a71bfde43e60e575eb56891"],
    ["Deposit rules","https://support.coindcx.com/articles/crypto-access-eligibility/do-i-need-to-provide-travel-rule-details-for-every-transaction/6a588db0f93a91dfe9f2d1a2"],
  ] : wu ? [["Western Union India","https://www.westernunion.com/blog/en/in/how-to-deposit-money-to-a-bank-account-in-india/"]]
    : wise ? [["Wise India","https://wise.com/help/articles/6Ld57xahm2DUgIB5yEn0ry/entering-inr-bank-details"]] : [];
  return <>
    <ul className={styles.track} data-connected="false">{items.map(([k,v])=><li key={k}><span>{k}</span><b>{v}</b></li>)}</ul>
    {dcx && <small>Check whether CoinDCX accepts a deposit from the sender before moving funds.</small>}
    <div className={styles.line}>{links.map(([label,url])=><a key={label} href={url} target="_blank" rel="noopener noreferrer">{label} ↗</a>)}</div>
  </>;
}
function journey(row: Payment, {currency,view,reference}: ChatComparison): Step[] {
  const coin = "asset" in row ? row : null;
  const direct = "provider_name" in row ? row : null;
  const funding = coin ? (coin.funding_method === "ach" ? "ACH" : methodText(coin.funding_method)) : "";
  const buy = venueName(coin?.legs.find(l => l.leg === "onramp")?.venue ?? "");
  const sell = venueName(coin?.offramp ?? "");
  const fee = (value?: string | null, unit?: string | null) => value == null ? "Unknown" : formatMoney(value,unit);
  if (view === "time") {
    if (coin) return [
      ["Funding · " + funding, coin.timing?.funding || "Unknown"],
      [chainName(coin.chain), coin.timing?.network || "Unknown"],
      ["Payout · " + sell, coin.timing?.payout || "Unknown"],
    ];
    return [["Delivery", direct ? formatDelivery(direct.delivery_minutes?.[0],direct.delivery_minutes?.[1],direct.delivery) :
      ("speed" in row && row.speed) || "Unknown"]];
  }
  if (view === "fees") {
    const lines: Step[] = [["Effective rate", formatRate(row.effective_rate) + " " + currency + "/USD"]];
    if (reference) lines.push(["Reference rate", formatRate(reference) + " " + currency + "/USD"]);
    if (coin) for (const leg of coin.legs) lines.push([
      (leg.leg === "transfer" ? chainName(coin.chain) : venueName(leg.venue)) + " fee", fee(leg.fee,leg.fee_currency),
    ]);
    if (direct) lines.push(["Listed fee",fee(direct.fee,direct.fee_currency)]);
    if ("name" in row) lines.push(["Typical total cost", fee(row.total_cost_usd?.typical,"USD")]);
    return lines;
  }
  if (coin) {
    const path:Step[] = [["Fund by " + funding, formatMoney(row.sender_total,"USD")]];
    for (const leg of coin.legs) {
      const label = leg.leg==="transfer" ? "Transfer" : leg.leg==="onramp" ? "Buy "+coin.asset : "Convert to "+currency;
      const venue = leg.leg==="transfer" ? chainName(coin.chain) : leg.leg==="onramp" ? buy : sell;
      const amount = leg.out_amount ? formatMoney(leg.out_amount,leg.out_currency)+" · " : "";
      path.push([label,venue,venue,amount+"Fee "+fee(leg.fee,leg.fee_currency)]);
    }
    return path;
  }
  return [[direct ? payIn(direct) : "Send", formatMoney(row.sender_total,"USD")],
          ["Provider", paymentName(row)], ["Receive", direct ? methodText(direct.pay_out) : currency]];
}

const titles = {flow:"How it moves", fees:"Rates and fees", recipient:"Recipient checklist", time:"Estimated timing", compare:"Comparison"};

export function RouteFocus({row,data}: {row:Payment; data:ChatComparison}) {
  const title = titles[data.view ?? "flow"];
  const name = paymentName(row);
  const flags = (row.flags ?? []).filter(f => f !== "estimated" && f !== "stale");
  return <section className={styles.focus} aria-label={title}>
    <div className={styles.brand}><Mark name={name}/>{name} · {title}</div>
    {row.flags?.includes("stale") && <strong>Old data</strong>}
    {data.view==="recipient" ? <Recipient row={row} currency={data.currency}/> : <>
    <ol className={styles.track} data-connected={data.view === "flow" || data.view === "time"}>
      {journey(row,data).map(([label,value,icon,note],i) => <li key={i}>
        <span>{icon && <Mark name={icon}/>}{label}</span><b>{value}</b>{note && <small>{note}</small>}
      </li>)}
    </ol>
    <div className={styles.total}>
      {"provider_name" in row ? "Direct quote" : "Estimated payout"} <b>{formatMoney(row.recipient_amount,data.currency)}</b>
    </div>
    {"provider_name" in row ? <small>Observed {formatUtcDateTime(row.observed_at)}</small> :
      <FeeDate date={row.fees_checked_on} checked={data.checked_at}/>}
    {data.view === "fees" && data.reference && <small>The effective rate shows what arrives per dollar paid. The reference rate is a benchmark before fees.</small>}
    {data.view === "fees" && "asset" in row && row.offramp==="coindcx" && <small>
      The conversion estimate includes trading fees and tax deductions. <a href="https://coindcx.com/vip" target="_blank" rel="noopener noreferrer">CoinDCX trading tiers ↗</a>
    </small>}
    {flags.length > 0 && <details><summary>What could change?</summary>
      {flags.map(f => <div key={f}>{flagText(f)}</div>)}</details>}
    </>}
  </section>;
}

export function PayoutRange({data}: {data:ChatHistory}) {
  return <section className={styles.paths} aria-label="Payout history">
    <b>Direct payout history · {formatMoney(data.amount,"USD")}</b>
    <small>{formatUtcDateTime(data.from)} – {formatUtcDateTime(data.to)}</small>
    {data.partial && <small>Partial history</small>}
    {data.series.map((s,i) => {
      const low = Number(s.lowest.recipient_amount), high = Number(s.highest.recipient_amount);
      const position = high === low ? 50 : 100 * (Number(s.last.recipient_amount) - low) / (high - low);
      return <div className={styles.focus} key={i}>
        <div className={styles.brand}><Mark name={s.provider_name}/>{s.provider_name} · {methodText(s.pay_in)} → {methodText(s.pay_out)}</div>
        <div className={styles.line}><span>Latest</span><strong>{formatMoney(s.last.recipient_amount,s.receive_currency)}</strong></div>
        {high > low && <>
          <div className={styles.scale} aria-hidden="true"><i style={{left:position+"%"}}/></div>
          <div className={styles.line}><small>Low {formatMoney(s.lowest.recipient_amount)}</small>
            <small>High {formatMoney(s.highest.recipient_amount)}</small></div>
        </>}
        <small>{s.points} observations · Last {formatUtcDateTime(s.last.observed_at)}</small>
      </div>;
    })}
  </section>;
}
