import {diagrams, setupStory} from './story.js';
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
let marketTab='全部线索', category='', taskTab='全部任务';
const portable=document.documentElement.hasAttribute('data-portable');
let preview,loading=portable,unavailable=false;
const browserRuntime=portable?import('./browser.js').then(module=>module.start()):null;

async function api(path,body){
  if(loading&&preview&&path==='weights')return preview.weights;
  if(loading&&preview&&path.startsWith('awards/'))return preview.awards[path.split('/')[1].split('?')[0]];
  if(loading&&path!=='state')throw Error(unavailable?'当前为只读预览，请刷新重试':'正在启动 Python 引擎，稍后即可操作');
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
  main.innerHTML=`${diagrams}<section class="chapter"><div class="inside"><div class="tag">04　/　BITTENSOR　·　拟建预测子网</div>
    <div class="row space"><h2>从一份招标清单到一条采购线索</h2>${nav('rules','子网机制')}</div>
    <div class="portals">
    <a href="#market"><small>01　BUYER</small><h2>买家市场 ↗</h2><p>比较历史命中率，解锁需求方和预计进口量。</p></a>
    <a href="#tasks"><small>02　MINER</small><h2>提交预测 ↗</h2><p>在中标前预判采购企业和品类，获取签名回执。</p></a>
    <a href="#verify"><small>03　VALIDATOR</small><h2>验证与结算 ↗</h2><p>核对中标记录和提单，复算矿工得分与权重。</p></a>
    </div>
    <div class="row space"><h2>已核验案例</h2>${nav('scores','查看矿工排名')}</div>
    ${table(['项目','中标需求方','需求物','演示共识','验证报告'],state.tasks.filter(task=>task.results).slice(0,2).map(task=>[project(task),task.winner,task.boq[0].name+'等 '+task.boq.length+' 项',task.support+'%',button('detail','查看案例 →','',task.id)]))}</div></section>`;
  setupStory();
}

function orders(){
  main.innerHTML=`<div class="tag">BUYER　/　我的采购</div>
  <div class="row"><div><h2>已购买的预测</h2><p>当前余额 ${state.balance} 积分　·　${state.orders.length} 笔订单</p></div>${nav('market','购买新预测')}</div>
  ${table(['项目','中标需求方','需求物','预测量','支出','状态','交付'],state.orders.map((item,index)=>{
    const task=findTask(item.task);
    return [project(task),item.winner,nameOf(task,item.hs),item.tier+' TEU',item.price+' 积分',stages[task.stage],button('order','查看详情 →','',index)];
  }))}
  ${state.orders.length?'':'<p>到买家市场按品类选购，解锁的线索会保存在这里。</p>'}`;
}

function delivery(lead){
  const task=findTask(lead.task);
  const goods=task.boq.find(item=>item.hs===lead.hs);
  const actual=task.actual?.[lead.hs];
  const fields=[
    ['中标需求方',lead.winner],['需求物',goods.name+' · HS '+goods.hs],
    ['招标清单需求',goods.quantity+' '+goods.unit],['预计海运进口量',lead.tier+' TEU　·　置信度 '+lead.p+'%'],
    ['项目地区',task.state+' · 美国'],['合同金额',money(task.amount)],
    ['矿工预判中标方',lead.bidder||'早期样本未记录'],['中标公告时间',stamp(task.awarded)],
    ['预测提交时间',stamp(lead.at)],['采购联系邮箱（演示）',lead.contact],
    ['订单时间',stamp(lead.bought)],['提单核定',actual==null?'待核验':actual+' TEU']
  ];
  show(`<div class="tag">已交付　/　${lead.task}</div><h2>${task.title}</h2>
    <p>${uid(lead.uid)}　·　${lead.price} 演示积分　·　${stages[task.stage]}</p>
    <div class="details">${fields.map(([name,value])=>`<div><small>${name}</small><strong>${value}</strong></div>`).join('')}</div>
    <div class="controls"><p>演示企业及邮箱，仅用于体验</p>${task.results?button('orderReport','查看核验结果','',task.id+'/'+lead.uid):''}${button('orders','前往我的采购 →','primary')}</div>`);
}

function evidence(){
  main.innerHTML=`<div class="tag">VALIDATOR　/　公开证据</div>
  <div class="row"><div><h2>美国联邦采购合同</h2><p>数据源 USAspending.gov　·　GSA　·　2025 年有交易的合同</p></div>
  <div class="tools"><select id="keyword"><option>HVAC</option><option>Elevator</option><option>Electrical</option><option>Valve</option></select>${portable?'':button('fetch','刷新官方记录','primary')}</div></div>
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
  const owned=leads.filter(lead=>lead.winner);
  const categories=new Map(leads.map(lead=>[lead.hs,nameOf(findTask(lead.task),lead.hs)]));
  const rows=leads.map((lead,index)=>({...lead,index})).filter(lead=>
    (!category||lead.hs===category)&&(marketTab==='全部线索'||lead.winner)).sort((first,second)=>second.task.localeCompare(first.task)||first.hs.localeCompare(second.hs)||second.price-first.price);
  main.innerHTML=`<div class="row" style="margin-bottom:20px"><h2>买家市场</h2>${nav('orders','我的采购')}</div><div class="stats">
    ${card('新中标项目',new Set(leads.map(item=>item.task)).size,'个')}
    ${card('待核验线索',leads.length,'条')}
    ${card('已解锁',owned.length,'条')}
    ${card('可用积分',state.balance,'演示积分')}
  </div>
  <div class="row"><div class="tools"><h2>采购机会</h2><div class="tabs">${['全部线索','已解锁'].map(tab=>button('marketTab',tab,marketTab===tab?'active':'',tab)).join('')}</div></div>
    <div class="tools"><select id="filter" aria-label="筛选品类"><option value="">全部品类</option>${[...categories].map(([hs,name])=>`<option value="${hs}" ${category===hs?'selected':''}>${name}</option>`).join('')}</select>${button('refresh','刷新')}</div>
  </div>
  ${table(['中标项目','采购品类','预测者','历史命中率','预测进口量','状态','站内交付'],rows.map(lead=>{
    const task=findTask(lead.task);
    const miner=state.miners.find(row=>row.uid===lead.uid);
    return [project(task),nameOf(task,lead.hs)+`<small>HS ${lead.hs}</small>`,uid(lead.uid),
      accuracy(miner)+`<small>${miner.total} 条已核验</small>`,
      lead.winner?`<strong>${lead.tier} TEU</strong><small>置信度 ${lead.p}%</small>`:'<span class="muted">•••　未解锁</span>',
      stages.awarded,button('lead',lead.winner?'查看线索':lead.price+' 积分购买',lead.winner?'':'primary',lead.index)];
  }))}
  <p>线索仅在中标后、核验前开放。核验完成后可在公开成绩中免费查看。</p>`;
}

function leadDialog(index){
  const lead=state.leads[index], task=findTask(lead.task);
  if(lead.winner) return delivery(lead);
  show(`<div class="tag">BUYER　/　采购线索</div><h2>${nameOf(task,lead.hs)}</h2>
    <p>${task.title}　·　HS ${lead.hs}　·　${uid(lead.uid)}</p>
    <div class="flow space">中标需求方 · 需求物 · 采购邮箱（演示） · 预测进口量 · 置信度 · 提交时间</div>
    <p class="space">该预测尚未核验。使用演示积分解锁，不涉及真实付款。</p>
    <div class="controls"><p>余额 ${state.balance} 积分</p>${button('buy','确认购买 · '+lead.price+' 积分','primary',index)}</div>`);
}

function tasks(){
  const rows=state.tasks.filter(task=>task.stage==='open'||task.mine).filter(task=>taskTab==='全部任务'||task.mine);
  main.innerHTML=`<div class="tag">MINER　/　贡献者</div>
    <div class="row"><div><h2>预测任务</h2><p>48 小时内、中标前提交，每个任务限一次。提交后密封存证。</p></div>${button('new','＋ 发布演示任务','primary')}</div>
    <div class="tabs space">${['全部任务','我的提交'].map(tab=>button('taskTab',tab,taskTab===tab?'active':'',tab)).join('')}</div>
    ${table(['招标项目','清单','参与矿工','截止时间','进度','操作'],rows.map(task=>[
      project(task),task.boq.length+' 个品类',task.participants,stamp(task.deadline),task.mine&&task.stage==='open'?tag('已密封','green'):stages[task.stage],
      task.mine?button('receipt','查看回执','',task.id):new Date(task.deadline)<=new Date()?'已截止':button('predict','提交预测 →','primary',task.id)
    ]))}<p>我的线索收入　<strong>${state.income} 演示积分</strong>　·　${nav('verify','查看验证进度')}</p>`;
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
    <div class="controls"><p>${draft?draft.model+'　·　可调整后提交':'勾选参与预测的品类'}</p>${button('submit','密封提交预测','primary',task.id)}</div>`);
}

function receipt(task){
  const entry=task.mine;
  show(`<div class="tag">已签名　/　${task.id}</div><h2>预测回执</h2><p>预计中标需求方　${entry.bidder||'早期样本未记录'}</p><p>${stamp(entry.at)}　·　${Object.keys(entry.signatures).length} 个本地验证者签名</p>
    ${table(['品类','预测量','置信度'],entry.predictions.map(item=>[nameOf(task,item.hs),item.tier+' TEU',item.p+'%']))}
    <p>SHA-256</p><code>${entry.proof}</code>
    <div class="controls">${button('toVerify','进入验证中心 →','primary',task.id)}</div>`);
}

function validators(){
  const pending=state.tasks.filter(task=>!['settled','void'].includes(task.stage));
  main.innerHTML=`<div class="tag">VALIDATOR　/　验证者</div>
    <div class="row"><div><h2>验证中心</h2>${nav('evidence','查询真实中标合同与核对提单')}<p>任务发布者推进演示时钟。中标后开放线索，满 45 天按到港提单复核。</p></div>${button('refresh','刷新')}</div>
    ${table(['任务','预测数','签名节点','阶段','演示时钟'],pending.map(task=>[
      project(task),task.participants,Object.keys(task.proofs[0].signatures).length+' / 3',stages[task.stage],
      !task.canAdvance?'仅发布者可操作':task.stage==='open'?button('award','公布中标方','',''+task.id):
      button('verify',task.stage==='pending'?'重采快照':'推进至第 45 天并核验','primary',task.id)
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
    <div class="row"><div><h2>${task.title}</h2><p>中标方　${task.winner}　·　中标后第 ${task.day} 天　·　演示提单</p></div>
      <div class="tools">${stages[task.stage]}${button('audit','重新采集并复算','',task.id)}${task.review||!state.configured?'':button('review','DeepSeek 独立复核','primary',task.id)}</div></div>
    ${task.review?`<div class="flow space"><strong>DeepSeek　${task.review.passed?'五项柜量一致':'存在差异，需复查'}</strong>　${escapeText(task.review.summary)}<small>${escapeText(task.review.model)} · ${stamp(task.review.at)} · ${escapeText(task.review.request)}</small></div>`:''}
    ${task.audit?`<p class="space">复算${task.audit.passed?'通过':'失败'}　${stamp(task.audit.at)}　·　结果哈希 ${task.audit.hash.slice(0,20)}…</p>`:''}
    <div class="row space"><h3>公开预测与得分</h3><div class="tabs">${task.results.map(row=>button('miner','UID '+row.uid+'　'+row.score.toFixed(3),row.uid===result.uid?'active':'',row.uid)).join('')}</div></div>
    <div class="flow">预判需求方　${result.bidder||'早期样本未记录'}　·　实际中标方　${task.winner}　·　${result.bidder?result.bidder===task.winner?'企业命中':'企业未命中':'未评分'}</div>
    ${table(['需求物','预测 TEU','置信度','核定 TEU',...(task.review?['DeepSeek TEU']:[]),'权重','判定','得分'],result.lines.map(line=>[
      nameOf(task,line.hs)+'<small>HS '+line.hs+'</small>',line.tier,line.p+'%',line.actual??'超限',
      ...(task.review?[task.review.actual[line.hs]??'超限']:[]),line.weight.toFixed(3),
      line.hit?tag('命中','green'):tag('未命中','gold'),`<strong class="${line.hit?'positive':'negative'}">${line.points.toFixed(3)}</strong>`
    ]))}
    <p>总分　<strong>${result.score.toFixed(3)}</strong>　·　命中 ${result.lines.filter(line=>line.hit).length} / ${result.lines.length}　·　提交时间 ${stamp(proof.at)}</p>
    <div class="row space"><h3>验证者快照</h3><span>质押共识　<strong>${task.support}%</strong></span></div>
    ${table(['本地节点','演示质押占比','原始响应哈希','快照哈希','复算结果哈希','处理'],task.nodes.map(node=>[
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
    ['运行边界','本地演示使用模拟招标、提单、质押及积分。三个节点共用本机后端。DeepSeek 辅助预测和复核，确定性规则负责结算。尚未上链。']
  ];
  main.innerHTML=`<div class="tag">BIDSIGHT　/　PREDICTION SUBNET</div><h2>子网机制</h2>
    <div class="flow space">招标清单 → 矿工密封提交 → 公布中标方 → 买方解锁线索 → 提单核验 → 公开成绩与权重</div>
    <div class="grid">${items.map(([label,text],index)=>`<article class="card"><h3><span>0${index+1}</span>${label}</h3><p>${text}</p></article>`).join('')}</div>`;
}

function render(){
  const [page='home',id]=(location.hash.slice(1)||'home').split('/');
  document.documentElement.classList.toggle('story',page==='home');
  $('#banner').hidden=page!=='home';
  $('#account').textContent=loading?(unavailable?'只读预览 · 刷新重试':'预览 · 引擎加载中'):(portable?'浏览器演示':'本地演示')+'　/　UID '+state.uid;
  document.querySelectorAll('nav a').forEach(link=>link.classList.toggle('active',link.hash==='#'+(page==='report'?'verify':page)));
  if(page==='report'&&findTask(id)?.results) detail(findTask(id),selection);
  else ({__proto__:null,home,market,orders,evidence,tasks,verify:validators,scores,rules}[page]||home)();
}

async function refresh(){
  state=await api('state');
  if(loading&&preview)modal.close();
  loading=false;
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
  if(event.target.id==='filter'){category=event.target.value;market()}
});
document.addEventListener('input',event=>{
  if($('#outcome')&&event.target.closest('dialog'))$('#outcome').replaceChildren();
  if(event.target.type==='range') event.target.nextElementSibling.textContent=event.target.value+'%';
});

async function act(action,id){
  const task=findTask(id);
  if(action==='weights')return show('<h2>本地权重向量</h2><pre>'+escapeText(JSON.stringify(await api('weights'),null,2))+'</pre>');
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
  if(action==='order')return delivery(state.orders[id]);
  if(action==='cases'){
    const result=await api('evidence-test');
    show(`<div class="tag">验证器自检　/　合成提单</div>
      <h2>${result.cases.filter(item=>item.passed).length} / ${result.cases.length} 项通过</h2>
      <p>Demo Harbor Mechanical　·　HS 841583　·　2026-01-01 起 45 天</p>
      ${table(['测试项目','原始记录','可用 TEU','判定','测试'],result.cases.map(item=>[
        item.title,item.rows.length+' 票',item.teu??'—',item.status,item.passed?tag('通过','green'):tag('失败','gold')]))}
      <details><summary>查看输入提单</summary>${result.cases.map(item=>`<p>${item.title}</p><code>${escapeText(item.content||'空记录').replaceAll('\\n','<br>')}</code>`).join('')}</details>
      <small>本机执行 · ${stamp(result.time)} · 不参与正式评分</small>`);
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
    await api(`unlock/${lead.task}/${lead.uid}/${lead.hs}`,{price:lead.price});
    await refresh();
    const index=state.leads.findIndex(item=>item.task===lead.task&&item.uid===lead.uid&&item.hs===lead.hs);
    if(index>=0) leadDialog(index); else modal.close();
    return;
  }
  if(action==='new') return show(`<div class="tag">OWNER　/　出题</div><h2>发布演示任务</h2>
    <select id="template" aria-label="选择清单">${state.templates.map((name,index)=>`<option value="${index}">${name}</option>`).join('')}</select>
    <div class="controls"><p>使用预置招标清单和三份模拟矿工预测</p>${button('publish','发布任务','primary')}</div>`);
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
    await api('tasks/'+id+'/submit',{version:task.version,bidder:$('#bidder').value,predictions});
    await refresh();
    return receipt(findTask(id));
  }
  if(action==='award'||action==='verify'){
    return show(`<div class="tag">演示时钟　/　${id}</div><h2>${task.title}</h2>
      <p>${action==='award'?'公布中标方后停止接收预测，未核验线索可按条解锁。':'推进至验证日，收回在售线索，公开历史结果并更新排名。'}</p>
      <div class="controls">${button('run-'+action,action==='award'?'确认公布':'执行核验','primary',id)}</div>`);
  }
  if(['run-award','run-verify','audit','review'].includes(action)){
    if(action==='review') await api('ai/'+id+'/review',{});
    else await api('tasks/'+id+'/'+action.replace('run-',''),{version:task.version});
    await refresh();
    modal.close();
    if(action==='run-award'){
      marketTab='全部线索';category='';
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
if(portable){
  const waiting=()=>{
    const landing=!location.hash||location.hash==='#home';
    document.documentElement.classList.toggle('story',landing);
    $('#banner').hidden=!landing;
    $('#account').textContent='加载本地核验引擎…';
    main.innerHTML=(landing?diagrams:'')+'<p class="space">正在启动浏览器中的 Python 工作台，首次加载约 18 MB…</p>';
    if(landing)setupStory();
  };
  waiting();
  fetch('./preview.json').then(response=>response.json()).then(data=>{
    if(!loading)return;
    preview=data;
    state=data.state;
    render();
  }).catch(()=>{});
  window.addEventListener('hashchange',()=>{if(!state){waiting();window.scrollTo(0,0)}});
}
refresh().catch(error=>{
  unavailable=true;
  if(preview){render();return}
  $('#account').textContent='加载失败';
  main.textContent='获取数据失败 · '+error.message;
});

