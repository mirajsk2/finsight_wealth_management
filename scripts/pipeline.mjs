import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const dirs = ['data/raw','data/validated','data/processed','data/quarantined','data/reports'];
for (const dir of dirs) fs.mkdirSync(path.join(root, dir), {recursive:true});

function csv(text) {
  const rows=[]; let row=[], field='', quoted=false;
  for (let i=0;i<text.length;i++) { const c=text[i];
    if (quoted) { if(c==='"' && text[i+1]==='"'){field+='"';i++;} else if(c==='"') quoted=false; else field+=c; }
    else if(c==='"') quoted=true; else if(c===','){row.push(field);field='';} else if(c==='\n'){row.push(field.replace(/\r$/,''));rows.push(row);row=[];field='';} else field+=c;
  }
  if(field.length||row.length){row.push(field.replace(/\r$/,''));rows.push(row);}
  const headers=rows.shift(); return rows.filter(r=>r.some(x=>x!=='')).map(r=>Object.fromEntries(headers.map((h,i)=>[h,r[i]??''])));
}
const read=(n)=>csv(fs.readFileSync(path.join(root,n),'utf8'));
const writeCsv=(name, rows)=> { if(!rows.length)return; const headers=Object.keys(rows[0]); const q=x=>{const s=String(x??'');return /[",\r\n]/.test(s)?`"${s.replaceAll('"','""')}"`:s}; fs.writeFileSync(path.join(root,name),[headers.map(q).join(','),...rows.map(r=>headers.map(h=>q(r[h])).join(','))].join('\n')+'\n'); };
const dateSort=(a,b)=>String(a.date).localeCompare(String(b.date));
const market=read('finsight_market_signals.csv').sort(dateSort);
const prices=read('finsight_portfolio_data.csv').sort(dateSort);
const risk=read('finsight_risk_profiles (1).csv');
const profileFields=['profile_id','risk_appetite','investment_horizon_yrs','capital_inr','min_equity_pct','max_equity_pct','expected_return_pct','max_drawdown_pct'];
const marketFields=['signal_id','ticker','date','open_price','close_price','volume','rsi_14','macd_signal','pe_ratio','sector','news_sentiment','recommended_action'];
const priceFields=['date','RELIANCE','TCS','HDFCBANK','INFY','ICICIBANK','WIPRO','BAJFINANCE','HCLTECH','market_nifty50'];
const dateValid=s=>/^\d{4}-\d\d-\d\d$/.test(s)&&!Number.isNaN(Date.parse(s));
const quality={generated_at:new Date().toISOString(),inputs:{},observations:[],decisions:[]};
function schema(name,rows,fields){const actual=rows.length?Object.keys(rows[0]):[];return {rows:rows.length,columns:actual.length,expected_columns:fields,missing_columns:fields.filter(f=>!actual.includes(f)),unexpected_columns:actual.filter(f=>!fields.includes(f)),missing_cells:rows.reduce((n,r)=>n+fields.filter(f=>r[f]==='').length,0)};}
quality.inputs.market_signals=schema('market',market,marketFields); quality.inputs.portfolio_prices=schema('prices',prices,priceFields);quality.inputs.risk_profiles=schema('risk',risk,profileFields);
const dupComplete=(rows)=>rows.length-new Set(rows.map(r=>JSON.stringify(r))).size;
const dupKeys=(rows,key)=>rows.length-new Set(rows.map(r=>key.map(k=>r[k]).join('|'))).size;
const num=(r,k)=>Number(r[k]);
quality.inputs.market_signals.duplicate_complete_rows=dupComplete(market); quality.inputs.market_signals.duplicate_signal_ids=dupKeys(market,['signal_id']);
quality.inputs.market_signals.repeated_ticker_date_rows=dupKeys(market,['ticker','date']);
quality.inputs.market_signals.date_range=[market[0]?.date,market.at(-1)?.date];
quality.inputs.market_signals.invalid_dates=market.filter(r=>!dateValid(r.date)).length;
quality.inputs.market_signals.invalid_prices=market.filter(r=>!(num(r,'open_price')>0)||!(num(r,'close_price')>0)).length;
quality.inputs.market_signals.abs_open_close_change_over_30pct=market.filter(r=>Math.abs(num(r,'close_price')/num(r,'open_price')-1)>.3).length;
quality.inputs.market_signals.rsi_out_of_range=market.filter(r=>num(r,'rsi_14')<0||num(r,'rsi_14')>100).length;
quality.inputs.market_signals.invalid_volume=market.filter(r=>num(r,'volume')<0).length;
quality.inputs.market_signals.non_numeric_values=Object.fromEntries(['open_price','close_price','volume','rsi_14','pe_ratio'].map(k=>[k,market.filter(r=>!Number.isFinite(num(r,k))).length]));
quality.inputs.market_signals.nonpositive_pe_ratio=market.filter(r=>num(r,'pe_ratio')<=0).length;
quality.inputs.market_signals.macd_categories=[...new Set(market.map(r=>r.macd_signal))].sort();
quality.inputs.market_signals.sentiment_categories=[...new Set(market.map(r=>r.news_sentiment))].sort();
quality.inputs.market_signals.invalid_actions=market.filter(r=>!['BUY','HOLD','SELL'].includes(r.recommended_action)).length;
quality.inputs.market_signals.invalid_tickers=market.filter(r=>!/^[A-Z0-9.-]+$/.test(r.ticker)).length;
quality.inputs.market_signals.action_distribution=Object.fromEntries(['BUY','HOLD','SELL'].map(x=>[x,market.filter(r=>r.recommended_action===x).length]));
quality.inputs.market_signals.tickers=[...new Set(market.map(r=>r.ticker))].length;
const sectorByTicker={}; for(const r of market)(sectorByTicker[r.ticker]??=new Set()).add(r.sector);
quality.inputs.market_signals.tickers_with_multiple_sectors=Object.entries(sectorByTicker).filter(([,s])=>s.size>1).length;
quality.inputs.market_signals.sector_conflicts=Object.fromEntries(Object.entries(sectorByTicker).filter(([,s])=>s.size>1).map(([t,s])=>[t,[...s].sort()]));
quality.inputs.portfolio_prices.duplicate_dates=dupKeys(prices,['date']); quality.inputs.portfolio_prices.date_range=[prices[0]?.date,prices.at(-1)?.date];
quality.inputs.portfolio_prices.invalid_dates=prices.filter(r=>!dateValid(r.date)).length;
quality.inputs.portfolio_prices.nonpositive_prices=prices.filter(r=>priceFields.slice(1).some(k=>!(num(r,k)>0))).length;
quality.inputs.portfolio_prices.non_numeric_values=Object.fromEntries(priceFields.slice(1).map(k=>[k,prices.filter(r=>!Number.isFinite(num(r,k))).length]));
quality.inputs.risk_profiles.duplicate_complete_rows=dupComplete(risk);
quality.inputs.risk_profiles.invalid_equity_ranges=risk.filter(r=>num(r,'min_equity_pct')<0||num(r,'max_equity_pct')>100||num(r,'min_equity_pct')>num(r,'max_equity_pct')).map(r=>({profile_id:r.profile_id,min:r.min_equity_pct,max:r.max_equity_pct,reason:'Equity allocation limits must remain within 0–100%; manual review required.'}));
quality.decisions.push('Preserved every raw CSV; no source file modified.','No market rows removed: price moves, duplicate ticker/date keys, and sector conflicts require provenance investigation.','Model input is a historical recommendation label; no future return labels are present.','Risk profile with max_equity_pct=110 retained and flagged; no silent correction.');
for (const [src,dest,rows] of [['finsight_market_signals.csv','data/raw/market_signals.csv',market],['finsight_portfolio_data.csv','data/raw/portfolio_prices.csv',prices],["finsight_risk_profiles (1).csv",'data/raw/risk_profiles.csv',risk]]) fs.copyFileSync(path.join(root,src),path.join(root,dest));
writeCsv('data/validated/market_signals.csv',market); writeCsv('data/validated/portfolio_prices.csv',prices);writeCsv('data/validated/risk_profiles.csv',risk);
const numericPriceFields=priceFields.slice(1);
const processedPrices=prices.map((r,i)=>{const out={...r}; for(const c of numericPriceFields){out[`${c}_daily_return`]=i?((num(r,c)/num(prices[i-1],c)-1).toFixed(8)):'';out[`${c}_cumulative_return`]=(num(r,c)/num(prices[0],c)-1).toFixed(8);out[`${c}_sma20`]=i>=19?(prices.slice(i-19,i+1).reduce((s,x)=>s+num(x,c),0)/20).toFixed(4):'';} return out;});
writeCsv('data/processed/portfolio_features.csv',processedPrices); writeCsv('data/processed/market_signals.csv',market);
fs.writeFileSync(path.join(root,'data/reports/data_quality_report.json'),JSON.stringify(quality,null,2));
const md=`# Initial Data Quality Report\n\nGenerated: ${quality.generated_at}\n\nRaw source CSVs are preserved unchanged in the project root and copied to data/raw/. No rows were silently dropped.\n\n## Dataset summary\n\n| Dataset | Rows | Columns | Missing cells | Date range |\n|---|---:|---:|---:|---|\n| Market signals | ${market.length} | ${quality.inputs.market_signals.columns} | ${quality.inputs.market_signals.missing_cells} | ${quality.inputs.market_signals.date_range.join(' to ')} |\n| Portfolio prices | ${prices.length} | ${quality.inputs.portfolio_prices.columns} | ${quality.inputs.portfolio_prices.missing_cells} | ${quality.inputs.portfolio_prices.date_range.join(' to ')} |\n| Risk profiles | ${risk.length} | ${quality.inputs.risk_profiles.columns} | ${quality.inputs.risk_profiles.missing_cells} | static examples |\n\n## Market-signal findings\n\n- Repeated ticker/date keys: ${quality.inputs.market_signals.repeated_ticker_date_rows}; duplicate complete rows: ${quality.inputs.market_signals.duplicate_complete_rows}; duplicate signal IDs: ${quality.inputs.market_signals.duplicate_signal_ids}.\n- Absolute open-to-close changes above 30%: ${quality.inputs.market_signals.abs_open_close_change_over_30pct}. This is an investigation threshold, not evidence of error.\n- Invalid/nonpositive open or close prices: ${quality.inputs.market_signals.invalid_prices}; RSI outside [0,100]: ${quality.inputs.market_signals.rsi_out_of_range}; negative volume: ${quality.inputs.market_signals.invalid_volume}; nonpositive P/E: ${quality.inputs.market_signals.nonpositive_pe_ratio}.\n- MACD categories: ${quality.inputs.market_signals.macd_categories.join(', ')}; sentiment categories: ${quality.inputs.market_signals.sentiment_categories.join(', ')}; invalid actions: ${quality.inputs.market_signals.invalid_actions}; invalid ticker formats: ${quality.inputs.market_signals.invalid_tickers}.\n- Tickers with multiple sector labels: ${quality.inputs.market_signals.tickers_with_multiple_sectors}. Sector mapping is not validated; do not use it as authoritative grouping.\n- Supplied label counts: ${Object.entries(quality.inputs.market_signals.action_distribution).map(([k,v])=>`${k} ${v}`).join(', ')}.\n- The supplied indicators/labels may be related. Provenance and leakage must be assessed before modeling; these records do not label future outcomes.\n\n## Other findings\n\n- Portfolio price series: ${quality.inputs.portfolio_prices.duplicate_dates} duplicate dates, ${quality.inputs.portfolio_prices.nonpositive_prices} rows containing nonpositive instrument values; adjustment status is unknown.\n- Risk profiles with invalid bounds: ${quality.inputs.risk_profiles.invalid_equity_ranges.length}. The 110% maximum for profile ${quality.inputs.risk_profiles.invalid_equity_ranges.map(x=>x.profile_id).join(', ')} is retained and flagged for manual review. Four profiles cannot support supervised risk classification.\n\n## Processing decisions\n\n${quality.decisions.map(x=>`- ${x}`).join('\n')}\n\n## Output files\n\n- Validated source-preserving copies: data/validated/\n- Price returns, cumulative return and trailing 20-row SMA: data/processed/portfolio_features.csv\n- Market modeling candidate (no filtering applied): data/processed/market_signals.csv\n- Machine-readable audit: data/reports/data_quality_report.json\n\nThe Node runner validates structure and basic value rules. Python implementations are supplied separately but were not executed in this environment (no Python interpreter installed).\n`;
fs.writeFileSync(path.join(root,'data/reports/data_quality_report.md'),md);
fs.writeFileSync(path.join(root,'docs/data_quality_report.md'),md);
console.log(`Pipeline completed: ${market.length} signals, ${prices.length} price rows, ${risk.length} profiles. Report: data/reports/data_quality_report.md`);
