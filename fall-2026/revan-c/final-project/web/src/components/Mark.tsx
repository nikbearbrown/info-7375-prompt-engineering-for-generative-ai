export function Mark({ name }: { name: string }) {
  const key = name.toLowerCase();
  const colors: Record<string, string> = { usdc:"#237bda", usdt:"#269879", coinbase:"#1260ff", base:"#1354ff", "western union":"#ffdc32" };
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" style={{flexShrink:0}}>
      {key === "wise" ? <path fill="#93ed8b" d="M1 3h21l-7 19h-5l5.6-15H8l2.2 3-4 4h6l-1.5 4H0l5.4-7.4Z"/> :
       key === "solana" ? <g><path fill="#57edc0" d="M5 3h18l-4 5H1Z"/><path fill="#77a4fc" d="M1 10h18l4 5H5Z"/><path fill="#ab72fa" d="M5 17h18l-4 5H1Z"/></g> :
       key === "ethereum" ? <g><path fill="#dce1f2" d="M12 0 4 13l8 4 8-4ZM4 14l8 10 8-10-8 5Z"/><path fill="#8691ad" d="M12 0v17l8-4ZM12 19v5l8-10Z"/></g> :
       <><circle cx="12" cy="12" r="12" fill={colors[key] ?? "#354750"}/>
       {key === "coinbase" ? <path d="M19 10a7.3 7.3 0 1 0 0 4h-4a3.8 3.8 0 1 1 0-4Z" fill="white"/> :
       <text x="12" y="17" textAnchor="middle" fontSize="14" fontWeight="bold" fill={key==="western union"?"black":"white"}>
         {key === "usdc" ? "$" : key === "usdt" ? "₮" : key === "base" ? "—" : name[0]?.toUpperCase()}
       </text>}</>}
    </svg>
  );
}
