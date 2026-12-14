import {principle, roles, incentive, setupStory} from './story.js';
const $ = selector => document.querySelector(selector);
const main = $('#main');
const modal = $('dialog');
const panel = $('#panel');
const money = amount => '$' + (amount/1e6).toFixed(1) + 'M';
const pct = number => (number*100).toFixed(1)+'%';
const stamp = value => new Date(value).toLocaleString('zh-CN',{hour12:false});
const escapeText = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const tag = (label,color='') => `<span class="pill ${color}">${label}</span>`;
const stages = {open:tag('预测中'),awarded:tag('待核验','gold'),pending:tag('待重采','gold'),settled:tag('已核验','green'),void:tag('已作废')};
const card = (label,value,unit='') => `<div class="card"><p>${label}</p><b>${value}<em>${unit}</em></b></div>`;
const button = (action,label,style='',id='') => `<button data-action="${action}" data-id="${id}" class="${style}">${label}</button>`;
const table = (titles,rows) => `<div class="box"><table><thead><tr>${titles.map(title=>'<th>'+title+'</th>').join('')}</tr></thead><tbody>${rows.map(row=>'<tr>'+row.map(cell=>'<td>'+cell+'</td>').join('')+'</tr>').join('')}</tbody></table>${rows.length?'':'<p class="empty">当前没有符合条件的记录</p>'}</div>`;
const project = task => `<strong>${task.title}</strong><small>${task.id}　·　${task.state}　·　${money(task.amount)}</small>`;
const uid = number => `<span class="uid">UID ${number}</span>${number===state.uid?'　我':''}`;
const findTask = id => state.tasks.find(item=>item.id===id);
const nameOf = (task,hs) => task.boq.find(item=>item.hs===hs).name;
const accuracy = row => row.total ? pct(row.hits/row.total) : '暂无成绩';
const nav = (hash,label) => `<a href="#${hash}" class="link">${label} →</a>`;
let state, selection, noticeTimer;
let marketTab='全部线索', category='', region='', minScore=0, sortBy='', taskTab='全部任务';
const portable=document.documentElement.hasAttribute('data-portable');
const browserRuntime=portable?import('./browser.js').then(module=>module.start()):null;
let snapshotRequested=false;

async function snapshot(){
  if(snapshotRequested)return null;
  snapshotRequested=true;
  try{
    const response=await fetch('./preview.json',{cache:'no-store'});
    if(!response.ok)return null;
    const preview=await response.json();
    return preview.state||null;
  }catch{
    return null;
  }
}

async function api(path,body){
  if(portable)return (await browserRuntime)(path,body);
  const response=await fetch('/api/'+path, body===undefined?{}:{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)
  });
  const data=await response.json();
  if(!response.ok) throw new Error(typeof data.detail==='string'?data.detail:'输入不符合要求');
  return data;
}

function notify(text){
  const notice=$('#notice');
  clearTimeout(noticeTimer);
  notice.textContent=text;
  notice.hidden=false;
  noticeTimer=setTimeout(()=>notice.hidden=true,4000);
}

function show(content){
  panel.innerHTML=content+'<p class="error" role="alert"></p>';
  modal.showModal();
}

function home(){
  main.innerHTML=`${principle}${roles}${incentive}<section class="chapter"><div class="inside"><div class="tag">05　/　BITTENSOR　·　拟建预测子网</div>
    <div class="row space"><h2>从一份招标清单到一条采购线索</h2>${nav('rules','子网机制')}</div>
    <div class="portals">
    <a href="#market"><small>01　BUYER</small><h2>买家市场 ↗</h2><p>比较历史命中率，解锁需求方和预计进口量。</p></a>
    <a href="miner.html"><small>02　MINER</small><h2>矿工工作台 ↗</h2><p>在中标前预判采购企业和品类，获取签名回执。</p></a>
    <a href="validator.html"><small>03　VALIDATOR</small><h2>验证者工作台 ↗</h2><p>核对中标记录和提单，复算矿工得分与权重。</p></a>
    </div>
    <div class="row space"><h2>案例库</h2>${nav('scores','查看矿工排名')}</div>
    ${table(['项目','中标需求方','需求物','需求方 / 货源验证','状态','验证报告'],state.tasks.slice(0,10).map(task=>[project(task),task.winner,
      task.boq.slice(0,3).map(item=>item.name).join('、')+'等 '+task.boq.length+' 项',
      task.source==='USAspending'?'USAspending 合同':'内部清单',stages[task.stage],button('detail',task.results?'查看验证报告 →':'查看任务 →','',task.id)]))}</div></section>`;
  setupStory();
}

function orders(){
  main.innerHTML=`<div class="tag">BUYER　/　我的采购</div>
  <div class="row"><div><h2>已购买的预测</h2><p>当前余额 ${state.balance} 积分　·　${state.orders.length} 笔订单</p></div>${nav('market','购买新预测')}</div>
  <div class="stats">
    ${card('累计支出',state.flow.buyerSpend,'积分')}
    ${card('核验命中价值',state.flow.buyerValue,'积分')}
    ${card('未命中支出',state.flow.buyerLoss,'积分')}
    ${card('矿工 / 验证 / 储备',state.flow.minerIncome+' / '+state.flow.validatorIncome+' / '+state.flow.reserve,'积分')}
  </div>
  <div class="flow space">平台总流水 ${state.flow.volume} 积分　·　已核验订单 ${state.flow.settledOrders} 笔　·　命中 ${state.flow.winningOrders} / 未命中 ${state.flow.losingOrders}　·　每笔 70% 归矿工、10% 归验证者、20% 记储备</div>
  ${table(['项目','中标需求方','行业 / 需求物','预测量','支出','状态','交付'],state.orders.map((item,index)=>{
    const task=findTask(item.task);
    return [project(task),item.winner,item.sector+`<small>${nameOf(task,item.hs)} · HS ${item.hs}</small>`,item.tier+' TEU',item.price+' 积分',stages[task.stage],button('order','查看交付文档 →','',index)];
  }))}
  ${state.orders.length?'':'<p>到买家市场按行业选购，解锁的线索会保存在这里。</p>'}`;
}

function cashflow(){
  const flow=state.flow;
  const rows=flow.ledger.map(item=>[
    `<strong>${item.task}</strong><small>HS ${item.hs}</small>`,
    uid(item.miner),
    item.buyer===state.uid?'我':uid(item.buyer),
    item.price+' 积分',
    item.share+' / '+(item.validatorShare??0)+' / '+item.reserve,
    item.hit===null?tag('待核验','gold'):item.hit?tag('命中 · 买家胜','green'):tag('未命中 · 买家亏',''),
    stamp(item.at)
  ]);
  main.innerHTML=`<div class="tag">ECONOMY　/　经济流通</div>
    <div class="row"><div><h2>谁付了，谁赚了</h2><p>资金流按后端订单账本逐笔统计。命中与亏损只有核验完成后才显示。</p></div>${nav('orders','我的采购')}</div>
    <div class="stats">
      ${card('总流水',flow.volume,'积分')}
      ${card('矿工总收入',flow.minerIncome,'积分')}
      ${card('平台储备',flow.reserve,'积分')}
      ${card('核验命中率',flow.settledOrders?pct(flow.winningOrders/flow.settledOrders):'待核验')}
    </div>
    ${table(['任务 / 品类','矿工','买家','成交价','矿工 / 验证者 / 储备','核验结果','成交时间'],rows)}
    <div class="flow space">定价：历史命中率 ≥ 60% 为 20 积分，否则 10 积分。70% 记矿工收入，10% 记验证者收入，20% 记储备。评分与成交量无关。</div>`;
}

let currentReport=null;
function documentView(key){
  const lead=state.leads.find(item=>item.key===key)||state.orders.find(item=>item.key===key);
  if(!lead){main.innerHTML='<p class="space">未找到已解锁的线索。</p>';return}
  main.innerHTML=`<div class="row"><div class="tag">DELIVERY　/　交付文档</div>${nav('orders','我的采购')}</div>
    <p class="space" id="docState">正在整理交付文档…</p>`;
  api('report/'+key,{}).then(report=>{
    if(location.hash!=='#doc/'+key)return;
    currentReport=report;
    $('#docState').outerHTML=docHtml(report);
  }).catch(error=>{
    const box=$('#docState');
    if(box) box.outerHTML=`<div class="flow space">${escapeText(error.message)}</div><div class="controls">${button('doc','重新生成','primary',key)}</div>`;
  });
}

function docHtml(report){
  const task=findTask(report.task);
  const miner=state.miners.find(row=>row.uid===report.miner.uid);
  const actual=task.actual?.[report.item.hs];
  const news=report.news.length
    ? `<ol class="refs">${report.news.map(item=>`<li><a href="${escapeText(item.link)}" target="_blank" rel="noopener">${escapeText(item.title)}</a><small>${escapeText(item.source||report.news_source.provider)}　·　${escapeText(item.date)}</small></li>`).join('')}</ol>`
    : '<p>未取得可引用的行业新闻，本文件不含新闻部分。</p>';
  return `<div class="docLayout"><article class="paper">
      <small>BidSight 交付文档　·　${report.task}　·　${stamp(report.generated)}</small>
      <h2>${escapeText(report.sector)}采购预测</h2>
      <h3>结论</h3>
      <div class="details">${[['中标需求方',report.winner],['需求物',report.item.name+' · HS '+report.item.hs],
        ['招标工程量',report.item.quantity+' '+report.item.unit],['预计海运进口量',report.tier+' TEU　·　置信度 '+report.p+'%'],
        ['项目',report.project.title+'　·　'+report.project.state],['合同金额',money(report.project.amount)],
        ['矿工预判中标方',report.miner.bidder||'早期样本未记录'],['预测提交时间',stamp(report.miner.at)],
        ['提单核定',actual==null?'待核验':actual+' TEU']].map(([name,value])=>`<div><small>${name}</small><strong>${escapeText(value)}</strong></div>`).join('')}</div>
      <h3>调研结果</h3><ul>${report.findings.map(item=>`<li>${escapeText(item.text)}<small>依据：${escapeText(item.basis)}</small></li>`).join('')}</ul>
      <h3>推断过程</h3><ol>${report.reasoning.map(item=>`<li><strong>${escapeText(item.step)}</strong>${escapeText(item.text)}</li>`).join('')}</ol>
      <h3>矿工调研说明</h3><p>${report.miner.note?escapeText(report.miner.note):'该预测未附调研说明。'}</p>
      <h3>行业新闻</h3>${news}
      <p class="fine">本文件由 ${escapeText(report.model)} 依据招标清单、矿工密封说明和公开新闻标题整理，不新增材料之外的事实。新闻为外部来源，平台不为其内容背书。预测在提单核验前不构成对实际进口量的保证。</p>
      <p class="fine">SHA-256　${report.hash}</p>
    </article>
    <aside class="side">
      <h3>交付说明</h3>
      <p>${escapeText(report.note)}</p>
      <div class="details">${[['预测者','UID '+report.miner.uid],['历史命中率',accuracy(miner)+'　·　'+miner.total+' 条已核验'],
        ['支付',report.price+' 积分'],['解锁时间',stamp(report.bought)],['采购联系文档',report.contact]]
        .map(([name,value])=>`<div><small>${name}</small><strong>${escapeText(value)}</strong></div>`).join('')}</div>
      <div class="controls">${button('docDownload','下载 Markdown','',report.key)}${button('print','打印 / 另存 PDF')}</div>
      ${task.results?`<div class="controls">${button('orderReport','查看核验结果 →','link',task.id+'/'+report.miner.uid)}</div>`:''}
    </aside></div>`;
}

function markdown(report){
  return [`# ${report.sector}采购预测`,'',
    `BidSight 交付文档 · ${report.task} · ${stamp(report.generated)}`,'',
    '## 交付说明',report.note,'',
    '## 结论',
    `- 中标需求方：${report.winner}`,
    `- 需求物：${report.item.name}（HS ${report.item.hs}）`,
    `- 招标工程量：${report.item.quantity} ${report.item.unit}`,
    `- 预计海运进口量：${report.tier} TEU，置信度 ${report.p}%`,
    `- 项目：${report.project.title} · ${report.project.state} · ${money(report.project.amount)}`,
    `- 矿工预判中标方：${report.miner.bidder||'未记录'}`,
    `- 预测者：UID ${report.miner.uid}，提交时间 ${stamp(report.miner.at)}`,
    `- 采购联系文档：${report.contact}`,'',
    '## 调研结果',...report.findings.map(item=>`- ${item.text}（依据：${item.basis}）`),'',
    '## 推断过程',...report.reasoning.map((item,index)=>`${index+1}. ${item.step}：${item.text}`),'',
    '## 矿工调研说明',report.miner.note||'该预测未附调研说明。','',
    '## 行业新闻',...(report.news.length?report.news.map(item=>`- [${item.title}](${item.link})　${item.source}　${item.date}`):['未取得可引用的行业新闻。']),'',
    `SHA-256 ${report.hash}`].join('\n');
}

function evidence(){
  main.innerHTML=`<div class="tag">VALIDATOR　/　公开证据</div>
  <div class="row"><div><h2>美国联邦采购合同</h2><p>数据源 USAspending.gov　·　GSA　·　2025 年有交易的合同</p></div>
  <div class="tools"><select id="keyword"><option>HVAC</option><option>Elevator</option><option>Electrical</option><option>Valve</option><option>Steel</option><option>Pump</option><option>Transformer</option><option>Roofing</option><option>Refrigeration</option></select>${portable?'':button('fetch','刷新官方记录','primary')}</div></div>
  <div class="row" style="margin-top:16px"><p>合同列表 × 授标详情 × 授权提单</p>${button('cases','运行 7 项验证测试')}</div>
  <div id="records"></div>
  <div class="flow space">合同可核对中标方及采购内容。海运进口量需另附提单，证据不足时不计分。</div>`;
  loadAwards(false);
}
let records=[];
async function loadAwards(refresh){
  const container=$('#records');
  const keyword=$('#keyword').value;
  container.innerHTML='<p class="space">读取 USAspending.gov 合同…</p>';
  try{
    const response=await api('awards/'+keyword+'?refresh='+refresh);
    if(container!==$('#records')||keyword!==$('#keyword').value)return;
    records=response.rows;
    renderRecords();
    const label={snapshot:'官方数据快照',fallback:'实时查询暂不可用 · 官方数据快照',live:'实时查询'}[response.mode];
    container.insertAdjacentHTML('afterbegin','<p style="margin-top:15px">'+label+' · '+stamp(response.at)+' · '+records.length+' 条</p>');
  }catch(error){container.textContent=error.message}
}
function renderRecords(){
  $('#records').innerHTML=table(['合同编号 / 生效日','中标需求方','合同内容','合同金额','查验'],records.map((row,index)=>[
    `<a href="${escapeText(row.url)}" target="_blank" rel="noopener">${escapeText(row.code)} ↗</a><small>${escapeText(row.start)}</small>`,
    escapeText(row.winner),escapeText(row.description),money(row.amount),button('inspect','对比验证','',index)]));
}

function inspect(index){
  const row=records[index];
  const info=row.details;
  const heading=info?`<p>签署日 ${escapeText(info.signed||'待补充')}　·　UEI ${escapeText(info.uei||'未披露')}　·　<a class="source" target="_blank" rel="noopener" href="${escapeText(info.source)}">查看合同详情 ↗</a></p>`:'<p>尚未取得合同详情，请核实中标日期</p>';
  const category={HVAC:'841583',Elevator:'842810',Valve:'848180',Electrical:'853710'}[$('#keyword').value];
  show(`<div class="tag">对比验证　/　${escapeText(row.code)}</div><h2>${escapeText(row.winner)}</h2>
  <p>${escapeText(row.description)}</p>${heading}
  <div class="tools space"><label>预判企业 <input id="company" placeholder="粘贴预测企业全名"></label>
  <label>授标日 <input type="date" id="date" value="${escapeText(info?.signed||'')}"></label></div>
  <div class="tools"><label>需求物 <select id="expected" style="width:auto">${state.tasks[0].boq.map(item=>`<option value="${item.hs}" ${category===item.hs?'selected':''}>${item.name} · ${item.hs}</option>`).join('')}</select></label>
    <label>预计 TEU <select id="volume" style="width:auto">${state.tiers.map(value=>`<option>${value}</option>`).join('')}</select></label></div>
  <p style="margin:16px 0 6px">授权提单 CSV · 企业名含逗号时加双引号 · 本机比对</p>
  <textarea id="bills" aria-label="提单数据">bill,importer,hs,arrival,units20,units40</textarea>
  <div class="controls"><p>签署日预填，可按授标公告修正</p>${button('check','对比验证','primary',index)}</div>
  <div id="outcome"></div>`);
}

function outcome(result){
  const box=$('#outcome');
  box.innerHTML=`<div class="flow space">${escapeText(result.message)}</div>
    ${table(['核对项','预测或合同列表','对照记录','结论'],[
      ['合同编号与企业',escapeText(result.code),'USAspending 同源详情',result.source],
      ['中标需求方',escapeText(result.expected||'未提供'),escapeText(result.actual),result.company],
      ['HS '+escapeText(result.hs),escapeText(result.forecast)+' TEU',result.amount==null?'—':result.amount+' TEU',result.volume]
    ])}
    ${result.rows.length?table(['提单号','进口商','HS','相对天数','TEU','结果'],result.rows.map(row=>[
      escapeText(row.bill),escapeText(row.importer),escapeText(row.hs),row.day,row.teu,row.reason])):''}
    <p>比对记录 SHA-256</p><code>${result.hash}</code>`;
  box.scrollIntoView({block:'start'});
}

function market(){
  const leads=state.leads;
  const owned=leads.filter(lead=>lead.unlocked);
  const enriched=leads.map((lead,index)=>{
    const task=findTask(lead.task);
    const miner=state.miners.find(row=>row.uid===lead.uid);
    return {lead,index,task,miner,region:'美国 · '+task.state,sector:lead.sector,
      rate:miner.total?miner.hits/miner.total:null};
  });
  const regions=[...new Set(enriched.map(item=>item.region))];
  const sectors=[...new Set(enriched.map(item=>item.sector))];
  const byDefault=(first,second)=>second.lead.task.localeCompare(first.lead.task)||
    first.sector.localeCompare(second.sector,'zh-CN')||second.lead.price-first.lead.price;
  const order={
    '':byDefault,
    'score-desc':(first,second)=>(second.rate??-1)-(first.rate??-1)||byDefault(first,second),
    'score-asc':(first,second)=>(first.rate??2)-(second.rate??2)||byDefault(first,second),
    region:(first,second)=>first.region.localeCompare(second.region,'zh-CN')||byDefault(first,second),
    sector:(first,second)=>first.sector.localeCompare(second.sector,'zh-CN')||byDefault(first,second)
  };
  const rows=enriched.filter(item=>(!category||item.sector===category)&&(!region||item.region===region)&&
    (!minScore||(item.rate!==null&&item.rate>=minScore))&&(marketTab==='全部线索'||item.lead.unlocked))
    .sort(order[sortBy]||byDefault);
  const choice=(id,label,current,options)=>`<select id="${id}" aria-label="${label}">${options.map(([value,text])=>
    `<option value="${value}" ${String(current)===String(value)?'selected':''}>${text}</option>`).join('')}</select>`;
  main.innerHTML=`<div class="row" style="margin-bottom:20px"><h2>买家市场</h2>${nav('orders','我的采购')}</div><div class="stats">
    ${card('新中标项目',new Set(leads.map(item=>item.task)).size,'个')}
    ${card('待核验线索',leads.length,'条')}
    ${card('已解锁',owned.length,'条')}
    ${card('可用积分',state.balance,'积分')}
  </div>
  <div class="row"><div class="tools"><h2>采购机会</h2><div class="tabs">${['全部线索','已解锁'].map(tab=>button('marketTab',tab,marketTab===tab?'active':'',tab)).join('')}</div></div>
    <div class="tools">${choice('region','筛选国家地区',region,[['','全部国家地区'],...regions.map(name=>[name,name])])}
      ${choice('filter','筛选商品类别',category,[['','全部商品类别'],...sectors.map(name=>[name,name])])}
      ${choice('score','筛选评分',minScore,[['','全部评分'],[.6,'评分 60% 及以上'],[.4,'评分 40% 及以上']])}
      ${choice('sort','排序',sortBy,[['','默认排序'],['score-desc','评分 高 → 低'],['score-asc','评分 低 → 高'],['region','国家地区'],['sector','商品类别']])}
      ${button('refresh','刷新')}</div>
  </div>
  ${table(['国家地区','商品类别','预测者','评分','预测进口量','状态','站内交付'],rows.map(item=>{
    const {lead,task,miner}=item;
    return [`<strong>${item.region.split(' · ')[0]}</strong><small>${task.state}</small>`,
      `<strong>${lead.sector}</strong><small>具体品类与 HS 交付后可见</small>`,uid(lead.uid),
      accuracy(miner)+`<small>${miner.total} 条已核验</small>`,
      lead.unlocked?`<strong>${lead.tier} TEU</strong><small>置信度 ${lead.p}%</small>`:'<span class="muted">•••　未解锁</span>',
      stages[task.stage],button('lead',lead.unlocked?'查看交付文档':lead.price+' 积分购买',lead.unlocked?'':'primary',item.index)];
  }))}
  <p>国家地区、商品类别和评分始终显示，筛选和排序只改变行顺序。具体品类、HS 编码、预计进口量、调研结果和推断过程在解锁后以文档交付。线索仅在中标后、核验前开放，核验完成后可在公开成绩中免费查看。</p>`;
}

function leadDialog(index){
  const lead=state.leads[index], task=findTask(lead.task);
  if(lead.unlocked) return navigate('doc/'+lead.key);
  show(`<div class="tag">BUYER　/　采购线索</div><h2>${lead.sector}</h2>
    <p>${task.title}　·　${uid(lead.uid)}</p>
    <div class="flow space">中标需求方 · 具体品类与 HS · 预计进口量 · 置信度 · 调研结果 · 推断过程 · 行业新闻</div>
    <p class="space">交付物是一份文档。该预测尚未核验，使用积分解锁，不涉及真实付款。</p>
    <div class="controls"><p>余额 ${state.balance} 积分</p>${button('buy','确认购买 · '+lead.price+' 积分','primary',index)}</div>`);
}

function tasks(){
  const rows=state.tasks.filter(task=>task.stage==='open'||task.mine).filter(task=>taskTab==='全部任务'||task.mine);
  main.innerHTML=`<div class="tag">MINER　/　贡献者</div>
    <div class="row"><div><h2>预测任务</h2><p>48 小时内、中标前提交，每个任务限一次。提交后密封存证。</p></div></div>
    <div class="tabs space">${['全部任务','我的提交'].map(tab=>button('taskTab',tab,taskTab===tab?'active':'',tab)).join('')}</div>
    ${table(['招标项目','清单','参与矿工','截止时间','进度','操作'],rows.map(task=>[
      project(task),task.boq.length+' 个品类',task.participants,stamp(task.deadline),task.mine&&task.stage==='open'?tag('已密封','green'):stages[task.stage],
      task.mine?button('receipt','查看回执','',task.id):new Date(task.deadline)<=new Date()?'已截止':button('predict','提交预测 →','primary',task.id)
    ]))}<p>我的线索收入　<strong>${state.income} 积分</strong>　·　${nav('verify','查看验证进度')}</p>`;
}

function predictor(task,draft){
  const list=draft?draft.predictions.map(item=>task.boq.find(row=>row.hs===item.hs)):task.boq;
  show(`<div class="tag">MINER　/　${task.id}</div><h2>${task.title}</h2>
    <div class="row"><p>${money(task.amount)}　·　至少 3 项，按表格顺序计权</p>${state.configured?button('draft',draft?'重新填入 DeepSeek 预测':'DeepSeek 辅助预测','',task.id):''}</div>
    <div class="tools" style="margin-top:14px"><label>预计中标需求方<select id="bidder">${(task.candidates||[]).map(name=>`<option ${draft?.bidder===name?'selected':''}>${name}</option>`).join('')}</select></label><small>中标公告核对企业 · 提单核对需求物</small></div>
    ${table(['需求物 / HS','工程量','难度','进口量 TEU','置信度'],list.map((item,index)=>{
      const answer=draft?.predictions[index];
      return [`<label><input type="checkbox" name="hs" value="${item.hs}" checked>${item.name}</label><small>${item.hs}</small>`,
        item.quantity+item.unit,item.difficulty.toFixed(2),
        `<select aria-label="${item.name}进口量">${state.tiers.map(value=>`<option ${answer?.tier===value?'selected':''}>${value}</option>`).join('')}</select>`,
        `<input type="range" aria-label="${item.name}置信度" min="0" max="100" step="5" value="${answer?.p??50}"><output>${answer?.p??50}%</output>`];
    }))}
    <p style="margin:16px 0 6px">调研说明　·　密封保存，买方解锁后随交付文档提供</p>
    <textarea id="note" maxlength="1500" aria-label="调研说明" placeholder="写下推断依据：看了哪些数据、为什么取这个档位。">${escapeText(draft?.note||'')}</textarea>
    <div class="controls"><p>${draft?draft.model+'　·　可调整后提交':'勾选参与预测的品类'}</p>${button('submit','密封提交预测','primary',task.id)}</div>`);
}

function receipt(task){
  const entry=task.mine;
  show(`<div class="tag">已签名　/　${task.id}</div><h2>预测回执</h2><p>预计中标需求方　${entry.bidder||'未记录'}</p><p>${stamp(entry.at)}　·　${Object.keys(entry.signatures).length} 个验证者签名</p>
    ${table(['品类','预测量','置信度'],entry.predictions.map(item=>[nameOf(task,item.hs),item.tier+' TEU',item.p+'%']))}
    <p>SHA-256</p><code>${entry.proof}</code>
    <div class="controls">${button('toVerify','进入验证中心 →','primary',task.id)}</div>`);
}

function validators(){
  const pending=state.tasks.filter(task=>!['settled','void'].includes(task.stage));
  main.innerHTML=`<div class="tag">VALIDATOR　/　验证者</div>
    <div class="row"><div><h2>验证中心</h2>${nav('evidence','查询真实中标合同与核对提单')}<p>中标后开放线索，满 45 天按到港提单复核。</p></div>${button('refresh','刷新')}</div>
    ${table(['任务','预测数','签名节点','阶段','流程时钟','提单'],pending.map(task=>[
      project(task),task.participants,(task.proofs.length?Object.keys(task.proofs[0].signatures).length:0)+' / 3',stages[task.stage],
      !task.canAdvance?'仅发布者可操作':task.stage==='open'?button('award','公布中标方','',''+task.id):
      button('verify',task.stage==='pending'?'重采快照':'推进至第 45 天并核验','primary',task.id),
      task.stage==='awarded'?button('evidence','上传 CSV','',task.id):task.billReport?task.billReport.total+' TEU':'待公布'
    ]))}
    ${portable?'':'<div class="row"><code id="header">Bittensor Finney　·　只读主网数据</code>'+button('chain','读取主网区块')+'</div>'}
    <h2 class="space">结算记录</h2>
    ${table(['项目','快照共识','有效提单量','状态','AI 复核','操作'],state.tasks.filter(task=>task.results).map(task=>[
      project(task),task.support+'%',Object.values(task.actual).reduce((sum,num)=>sum+num,0)+' TEU',stages[task.stage],
      task.review?(task.review.passed?tag('一致','green'):tag('有差异','gold')):'未复核',button('detail','查看验证报告 →','',task.id)
    ]))}`;
}

function scores(){
  main.innerHTML=`<div class="tag">PERFORMANCE　/　公开成绩</div>
    <div class="row"><div><h2>矿工排行榜</h2><p>精度 70%　·　高难度命中 20%　·　在途信用 10%</p></div>${button('refresh','刷新')}</div>
    ${table(['排名','矿工','在途任务','已结算','Top-5 命中率','Brier 误差','累计得分','奖励权重'],state.miners.map((miner,index)=>[
      '#'+(index+1),uid(miner.uid),miner.pending,miner.count,accuracy(miner),miner.total?(miner.brier/miner.total).toFixed(3):'—',
      miner.score.toFixed(3),`<progress value="${miner.weight}" max="1"></progress>${pct(miner.weight)}`
    ]))}
    <div class="row"><p>Bittensor 拟提交权重 · 本地 UID，未广播</p>${button('weights','查看权重向量 JSON ↗','link')}</div><h2 class="space">历史预测</h2>
    ${table(['项目','中标方','参与矿工','共识','核验明细'],state.tasks.filter(task=>task.results).map(task=>[
      project(task),task.winner,task.participants,task.support+'%',button('detail','公开记录 →','',task.id)
    ]))}`;
}

function detail(task,miner){
  const result=task.results.find(item=>item.uid===Number(miner))||task.results.find(item=>item.uid===state.uid)||task.results[0];
  selection=result.uid;
  const proof=task.proofs.find(entry=>entry.uid===result.uid);
  main.innerHTML=`<div class="row"><div class="tag">VERIFICATION　/　${task.id}</div>${nav('verify','返回验证中心')}</div>
    <div class="row"><div><h2>${task.title}</h2><p>中标方　${task.winner}　·　中标后第 ${task.day} 天　·　提单证据</p></div>
      <div class="tools">${stages[task.stage]}${button('audit','重新采集并复算','',task.id)}${task.review||!state.configured?'':button('review','DeepSeek 独立复核','primary',task.id)}</div></div>
    ${task.review?`<div class="flow space"><strong>DeepSeek　${task.review.passed?'五项柜量一致':'存在差异，需复查'}</strong>　${escapeText(task.review.summary)}<small>${escapeText(task.review.model)} · ${stamp(task.review.at)} · ${escapeText(task.review.request)}</small></div>`:''}
    ${task.audit?`<p class="space">复算${task.audit.passed?'通过':'失败'}　${stamp(task.audit.at)}　·　结果哈希 ${task.audit.hash.slice(0,20)}…</p>`:''}
    <div class="row space"><h3>公开预测与得分</h3><div class="tabs">${task.results.map(row=>button('miner','UID '+row.uid+'　'+row.score.toFixed(3),row.uid===result.uid?'active':'',row.uid)).join('')}</div></div>
    <div class="flow">预判需求方　${result.bidder||'未记录'}　·　实际中标方　${task.winner}　·　${result.bidder?result.bidder===task.winner?'企业命中':'企业未命中':'未评分'}</div>
    ${table(['需求物','预测 TEU','置信度','核定 TEU',...(task.review?['DeepSeek TEU']:[]),'权重','判定','得分'],result.lines.map(line=>[
      nameOf(task,line.hs)+'<small>HS '+line.hs+'</small>',line.tier,line.p+'%',line.actual??'超限',
      ...(task.review?[task.review.actual[line.hs]??'超限']:[]),line.weight.toFixed(3),
      line.hit?tag('命中','green'):tag('未命中','gold'),`<strong class="${line.hit?'positive':'negative'}">${line.points.toFixed(3)}</strong>`
    ]))}
    <p>总分　<strong>${result.score.toFixed(3)}</strong>　·　命中 ${result.lines.filter(line=>line.hit).length} / ${result.lines.length}　·　提交时间 ${stamp(proof.at)}</p>
    <div class="row space"><h3>验证者快照</h3><span>质押共识　<strong>${task.support}%</strong></span></div>
    ${table(['验证节点','质押占比','原始响应哈希','快照哈希','复算结果哈希','处理'],task.nodes.map(node=>[
      node.name,node.stake+'%',node.raw.slice(0,14),node.snapshot.slice(0,14),node.result.slice(0,14),
      node.adopted?tag('采用多数快照','gold'):tag('共识一致','green')
    ]))}
    <details><summary>到港提单与纳入情况</summary>
      ${table(['提单','进口商','HS','中标后','TEU','判定'],task.rows.map(row=>[row.bill,row.importer,row.hs,row.day+' 天',row.teu,
        row.importer!==task.winner.toUpperCase()?'主体不符':row.day>=45?'超出窗口':task.actual[row.hs]===null?'超出上限':'纳入']))}
    </details>
    <details><summary>签名存证与复算数据</summary><p>预测哈希</p><code>${proof.proof}</code><p>规范快照</p><code>${task.snapshot}</code>
      <div class="controls">${button('download','下载公开验证包 JSON','',task.id)}</div></details>`;
}

function rules(){
  const items=[
    ['产品价值','出口工厂和跨境贸易团队按品类查看中标方的海运进口量预测，判断报价优先级。'],
    ['奖励与防作弊','在途信用 10%，预测精度 70%，高难度命中 20%。每人每任务只交一次，密封存储，至少两名验证者签名。高置信误判扣分。'],
    ['矿工交付','输入为招标清单、合同额和历史分布。输出为 HS 六位码、进口档位和置信度。48 小时内且中标前提交 3–10 项，覆盖率至少 50%。'],
    ['验证与评分','中标后 45 天，验证者核对提单主体、到港时间、HS 和柜量。按质押选取规范快照，再独立复算。单项得分 = 权重 × (2py − p²)，p 为置信度，命中时 y = 1。'],
    ['线索交付','出口商比较不同矿工的历史成绩，逐条解锁。线索费 70% 记入矿工收入，30% 记入回购储备。售出与否不改变评分。'],
    ['运行边界','合同与项目来自 USAspending，提单由验证者上传 CSV 后核对。三个验证节点共用本机后端，DeepSeek 辅助预测和复核，确定性规则负责结算。尚未广播权重。']
  ];
  main.innerHTML=`<div class="tag">BIDSIGHT　/　PREDICTION SUBNET</div><h2>子网机制</h2>
    <div class="flow space">招标清单 → 矿工密封提交 → 公布中标方 → 买方解锁线索 → 提单核验 → 公开成绩与权重</div>
    <div class="grid">${items.map(([label,text],index)=>`<article class="card"><h3><span>0${index+1}</span>${label}</h3><p>${text}</p></article>`).join('')}</div>`;
}

function render(){
  const [page='home',id]=(location.hash.slice(1)||'home').split('/');
  document.documentElement.classList.toggle('story',page==='home');
const bannerNode=$('#banner');
if(bannerNode)bannerNode.hidden=page!=='home';
  $('#account').textContent=(portable?'浏览器核验':'本地工作台')+'　/　UID '+state.uid;
  document.querySelectorAll('nav a').forEach(link=>link.classList.toggle('active',link.hash==='#'+(page==='report'?'verify':page)));
  if(document.body.dataset.role==='miner'&&!['tasks','scores','detail'].includes(page)){
    location.hash='tasks';return;
  }
  if(document.body.dataset.role==='validator'&&!['verify','report','evidence','scores','detail'].includes(page)){
    location.hash='verify';return;
  }
  if(page==='report'&&findTask(id)?.results) detail(findTask(id),selection);
  else if(page==='doc') documentView(id);
  else ({__proto__:null,home,market,orders,cashflow,evidence,tasks,verify:validators,scores,rules}[page]||home)();
}

async function refresh(){
  state=await api('state');
  render();
}

function navigate(hash){
  modal.close();
  if(location.hash==='#'+hash) render();
  else location.hash=hash;
  window.scrollTo(0,0);
}

window.addEventListener('hashchange',()=>{if(state){modal.close();render();window.scrollTo(0,0)}});
document.addEventListener('change',event=>{
  if(event.target.id==='keyword')loadAwards(false);
  const apply={filter:value=>category=value,region:value=>region=value,score:value=>minScore=Number(value),sort:value=>sortBy=value};
  if(apply[event.target.id]){apply[event.target.id](event.target.value);market()}
});
document.addEventListener('input',event=>{
  if($('#outcome')&&event.target.closest('dialog'))$('#outcome').replaceChildren();
  if(event.target.type==='range') event.target.nextElementSibling.textContent=event.target.value+'%';
});

async function act(action,id){
  const task=findTask(id);
  if(action==='weights')return show('<h2>拟提交权重向量</h2><pre>'+escapeText(JSON.stringify(await api('weights'),null,2))+'</pre>');
  if(action==='film'){
    modal.classList.add('cinema');
    show('<video src="BidSight.mp4" controls autoplay playsinline aria-label="BidSight 产品实操"></video>');
    modal.addEventListener('close',()=>{panel.replaceChildren();modal.classList.remove('cinema')},{once:true});
    return;
  }
  if(action==='chain'){
    const header=await api('finney');
    if($('#header')) $('#header').textContent='Finney 主网区块 #'+header.block+' · '+header.hash;
    return;
  }
  if(action==='orders')return navigate('orders');
  if(action==='order')return navigate('doc/'+state.orders[id].key);
  if(action==='doc')return documentView(id);
  if(action==='docDownload'){
    const file=new Blob([markdown(currentReport)],{type:'text/markdown'});
    const anchor=document.createElement('a');
    anchor.href=URL.createObjectURL(file);anchor.download=currentReport.task+'-'+currentReport.key+'.md';anchor.click();
    setTimeout(()=>URL.revokeObjectURL(anchor.href),2000);
    return;
  }
  if(action==='print')return window.print();
  if(action==='cases'){
    const result=await api('evidence-test');
    show(`<div class="tag">验证器自检　/　提单规则用例</div>
      <h2>${result.cases.filter(item=>item.passed).length} / ${result.cases.length} 项通过</h2>
      <p>真实中标合同　·　HS 841583　·　授标日起 45 天</p>
      ${table(['测试项目','原始记录','可用 TEU','判定','测试'],result.cases.map(item=>[
        item.title,item.rows.length+' 票',item.teu??'—',item.status,item.passed?tag('通过','green'):tag('失败','gold')]))}
      <details><summary>查看输入提单</summary>${result.cases.map(item=>`<p>${item.title}</p><code>${escapeText(item.content||'空记录').replaceAll('\\n','<br>')}</code>`).join('')}</details>
      <small>本机执行 · ${stamp(result.time)} · 规则自检</small>`);
    return;
  }
  if(action==='inspect')return inspect(id);
  if(action==='fetch')return loadAwards(true);
  if(action==='check'){
    const result=await api('check',{url:records[id].url,company:$('#company').value,tier:$('#volume').value,date:$('#date').value,hs:$('#expected').value,csv:$('#bills').value});
    outcome(result);
    return;
  }
  if(action==='refresh') return refresh();
  if(action==='marketTab'){marketTab=id;return market()}
  if(action==='taskTab'){taskTab=id;return tasks()}
  if(action==='lead') return leadDialog(id);
  if(action==='buy'){
    const lead=state.leads[id];
    await api('unlock/'+lead.key,{price:lead.price});
    await refresh();
    return navigate('doc/'+lead.key);
  }
  if(action==='new') return show(`<div class="tag">OWNER　/　出题</div><h2>发布任务</h2>
    <select id="template" aria-label="选择清单">${state.templates.map((name,index)=>`<option value="${index}">${name}</option>`).join('')}</select>
    <div class="controls"><p>清单来自真实中标合同，系统生成初始密封预测</p>${button('publish','发布任务','primary')}</div>`);
  if(action==='publish'){
    const result=await api('publish/'+$('#template').value,{});
    taskTab='全部任务';
    await refresh();
    return predictor(findTask(result.id));
  }
  if(action==='predict') return predictor(task);
  if(action==='draft') return predictor(task,await api('ai/'+id+'/predict',{}));
  if(action==='receipt') return receipt(task);
  if(action==='toVerify') return navigate(task.results?'report/'+id:'verify');
  if(action==='submit'){
    const predictions=[...panel.querySelectorAll('input:checked')].map(item=>{
      const row=item.closest('tr');
      return {hs:item.value,tier:row.querySelector('select').value,p:Number(row.querySelector('[type=range]').value)};
    });
    await api('tasks/'+id+'/submit',{version:task.version,bidder:$('#bidder').value,predictions,note:$('#note').value});
    await refresh();
    return receipt(findTask(id));
  }
  if(action==='evidence'){
    if(document.body.dataset.role==='miner')throw new Error('请在验证者工作台操作');
    return show(`<div class="tag">VALIDATOR　/　提单证据</div><h2>${task.title}</h2>
      <p>导出真实中标合同，粘贴中标方提单 CSV。字段：bill, importer, hs, arrival, units20, units40。</p>
      <textarea id="bills" aria-label="提单 CSV" placeholder="bill,importer,hs,arrival,units20,units40"></textarea>
      <div class="controls">${button('save-evidence','核对并提交','primary',task.id)}</div>`);
  }
  if(action==='save-evidence'){
    const csv=$('#bills').value;
    await api('tasks/'+id+'/evidence',{version:task.version,csv,bills:[{hs:task.boq[0].hs}]});
    await refresh();
    modal.close();
    return notify('提单已核对');
  }
  if(action==='award'||action==='verify'){
    if(document.body.dataset.role==='miner')throw new Error('请在验证者工作台操作');
    return show(`<div class="tag">流程时钟　/　${id}</div><h2>${task.title}</h2>
      <p>${action==='award'?'公布中标方后停止接收预测，未核验线索可按条解锁。':'推进至验证日，收回在售线索，公开历史结果并更新排名。'}</p>
      <div class="controls">${button('run-'+action,action==='award'?'确认公布':'执行核验','primary',id)}</div>`);
  }
  if(['run-award','run-verify','audit','review'].includes(action)){
    if(document.body.dataset.role==='miner')throw new Error('请在验证者工作台操作');
    if(action==='review') await api('ai/'+id+'/review',{});
    else await api('tasks/'+id+'/'+action.replace('run-',''),{version:task.version});
    await refresh();
    modal.close();
    if(action==='run-award'){
      marketTab='全部线索';category='';region='';minScore=0;
      navigate('market');
      notify('已开放未核验线索');
    }
    if(action==='run-verify'){
      if(findTask(id).results){selection=null;navigate('report/'+id)}
      else notify('未达共识，暂缓结算');
    }
    return;
  }
  if(action==='orderReport'){const [projectId,miner]=id.split('/');selection=miner;return navigate('report/'+projectId)}
  if(action==='detail'){selection=null;return navigate('report/'+id)}
  if(action==='miner') return detail(findTask(location.hash.split('/')[1]),id);
  if(action==='download'){
    const file=new Blob([JSON.stringify({task,publicKeys:state.validators},null,2)],{type:'application/json'});
    const anchor=document.createElement('a');
    anchor.href=URL.createObjectURL(file);anchor.download=id+'-audit.json';anchor.click();
    setTimeout(()=>URL.revokeObjectURL(anchor.href),2000);
  }
}

document.addEventListener('click',async event=>{
  const target=event.target.closest('[data-action]');
  if(!target)return;
  const original=target.textContent;
  target.disabled=true;
  if(modal.open) panel.querySelector('.error').textContent='';
  try{
    if(['chain','fetch'].includes(target.dataset.action))target.textContent='正在查询…';
    if(['draft','review'].includes(target.dataset.action))target.textContent='DeepSeek 处理中…';
    await act(target.dataset.action,target.dataset.id);
  }catch(error){
    if(modal.open)panel.querySelector('.error').textContent=error.message;
    else notify(error.message);
  }finally{
    target.disabled=false;
    target.textContent=original;
  }
});
let booted=false;
if(portable){
  const waiting=()=>{
    if(booted)return;
    const role=document.body.dataset.role;
    const landing=!role&&(!location.hash||location.hash==='#home');
    document.documentElement.classList.toggle('story',landing);
    const waitingBanner=$('#banner');
    if(waitingBanner)waitingBanner.hidden=!landing;
    $('#account').textContent=role?'初始化工作台…':'加载本地核验引擎…';
    if(!role)main.innerHTML='<p class="space">正在启动浏览器中的 Python 工作台，首次加载约 18 MB…</p>';
    if(landing)setupStory();
  };
  waiting();
  window.addEventListener('hashchange',()=>{if(!state){waiting();window.scrollTo(0,0)}});
}
(async()=>{
  const preview=portable?await snapshot():null;
  if(preview&&document.body.dataset.role){
    state=preview;
    render();
    booted=true;
    try{state=await api('state');render()}catch{return}
    return;
  }
  try{
    if(preview){state=preview;render()}
    state=await api('state');
    render();
  }catch(error){
    if(preview)return;
    $('#account').textContent='加载失败';
    main.textContent='获取数据失败 · '+error.message;
    return;
  }
  booted=true;
})();

