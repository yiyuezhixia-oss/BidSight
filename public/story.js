function wire(path,color='#809aff',delay=0){
  return `<path d="${path}" fill="none" stroke="${color}" stroke-opacity=".5" stroke-width="2"/>
    <circle r="4" fill="${color}" class="packet"><animateMotion dur="2.4s" repeatCount="indefinite" begin="-${delay}s" path="${path}"/></circle>`;
}

function node(left,top,code,title,subtitle,color='#839dff',wide=232){
  return `<g transform="translate(${left} ${top})">
    <rect width="${wide}" height="132" rx="12" fill="#0d1226" stroke="${color}" stroke-opacity=".55"/>
    <text x="22" y="33" fill="${color}" font-family="Consolas, monospace" font-size="15">${code}</text>
    <text x="22" y="74" fill="white" font-size="24" font-weight="600">${title}</text>
    <text x="22" y="108" fill="#aeb9d6" font-size="16">${subtitle}</text></g>`;
}
function lane(left,top,wide,code,title,lines,note,color){
  return `<g transform="translate(${left} ${top})">
    <rect width="${wide}" height="172" rx="12" fill="#0d1226" stroke="${color}" stroke-opacity=".55"/>
    <text x="22" y="34" fill="${color}" font-family="Consolas, monospace" font-size="15">${code}</text>
    <text x="22" y="70" fill="white" font-size="22" font-weight="600">${title}</text>
    ${lines.map((line,index)=>`<text x="22" y="${102+index*24}" fill="#aeb9d6" font-size="16">${line}</text>`).join('')}
    <text x="22" y="156" fill="${color}" font-size="15">${note}</text></g>`;
}
function role(left,top,wide,code,title,lines,note,color){
  return `<g transform="translate(${left} ${top})">
    <rect width="${wide}" height="196" rx="12" fill="#0d1226" stroke="${color}" stroke-opacity=".55"/>
    <text x="22" y="34" fill="${color}" font-family="Consolas, monospace" font-size="15">${code}</text>
    <text x="22" y="70" fill="white" font-size="22" font-weight="600">${title}</text>
    ${lines.map((line,index)=>`<text x="22" y="${102+index*24}" fill="#aeb9d6" font-size="16">${line}</text>`).join('')}
    <text x="22" y="180" fill="${color}" font-size="15">${note}</text></g>`;
}
function chip(left,top,wide,status,title,source,color){
  return `<g transform="translate(${left} ${top})">
    <rect width="${wide}" height="88" rx="10" fill="#0d1226" stroke="${color}" stroke-opacity=".55"/>
    <text x="20" y="30" fill="${color}" font-family="Consolas, monospace" font-size="14">${status}</text>
    <text x="20" y="58" fill="white" font-size="20" font-weight="600">${title}</text>
    <text x="20" y="78" fill="#aeb9d6" font-size="14">${source}</text></g>`;
}
const mint='#5ae9c4',pink='#ff4495',grey='#8b93b8';
export const principle=`<section class="chapter"><div class="inside">
  <div class="tag">02　/　业务原理</div>
  <h2>中标之后的缺口，就是跨境订单。</h2>
  <p>海外政府招标 → 企业中标 → 中标方出现产能或上游供应缺口 → 跨境商家与工厂主动接洽 → 寄样 → 确认订单。BidSight 省掉的，是中间那段判断时间。</p>
  <svg viewBox="0 0 1190 504" role="img" aria-label="政府招标到企业中标，中标方出现供给缺口，跨境商家接洽、寄样、成交；人工调研需要逐家判断自供还是外购，BidSight 直接给出中标方、需求物和预计进口量">
    <text x="10" y="44" fill="#aeb9d6" font-family="Consolas, monospace" font-size="15">PART 1　跨境商家怎么接上这笔招标</text>
    ${wire('M206 136H250')}${wire('M446 136H490',pink,.6)}${wire('M686 136H730')}${wire('M926 136H970',mint,1.2)}
    ${node(10,70,'01   TENDER','政府招标','地方政府采购清单','#839dff',196)}
    ${node(250,70,'02   AWARD','企业中标','拿到合同与交付期','#839dff',196)}
    ${node(490,70,'03   GAP','供给缺口','产能或上游供应不足',pink,196)}
    ${node(730,70,'04   OUTREACH','商家接洽','跨境卖家与工厂联系','#839dff',196)}
    ${node(970,70,'05   ORDER','寄样成单','样品通过后确认订单',mint,196)}
    ${wire('M588 202V240H290V284')}${wire('M588 202V240H900V284',pink,.8)}
    <text x="600" y="230" fill="${mint}" font-size="16">缺口才是跨境贸易的切入点</text>
    <text x="10" y="270" fill="#aeb9d6" font-family="Consolas, monospace" font-size="15">PART 2　谁值得先报价</text>
    ${lane(10,284,560,'MANUAL','传统做法 · 人工调研',['翻中标公告，逐家判断自供还是外购','再猜它缺什么、缺多少，然后逐个联系'],'慢 · 大量时间花在不需要外购的企业上','#8b93b8')}
    ${lane(620,284,560,'BIDSIGHT','BidSight · 提前算出来',['中标方 + 需求物 / HS 编码','预计进口量 + 置信度，按品类解锁'],'早 · 先知道谁可能进口、进口什么、进口多少',pink)}
    <text x="10" y="490" fill="#aeb9d6" font-size="16">BidSight 不替你判断自供还是外购，只把「谁可能进口什么、进口多少」提前算出来。</text>
  </svg>
  <a href="#market">按品类查看预测　↗</a></div></section>`;

export const roles=`<section class="chapter"><div class="inside">
  <div class="tag">03　/　三方角色</div>
  <h2>三方各做一件事，预测才算数。</h2>
  <p>矿工提前预测，买家按成绩选购，验证者到期核验。提交即签名存证，结算只认可复算的结果。</p>
  <svg viewBox="0 0 1190 426" role="img" aria-label="矿工提交预测，买家按成绩解锁，验证者到期核验；核验证据目前只有授标合同与授权提单">
    ${wire('M370 106H420')}${wire('M780 106H830',mint,.8)}
    ${role(10,8,360,'01   MINER','矿工 · 做预测',['调研招标与中标方，提交预测','预判中标企业、需求物、进口档位','附调研说明，签名后密封存证'],'产出：谁进口、进口什么、进口多少','#839dff')}
    ${role(420,8,360,'02   BUYER','买家 · 买预测',['看矿工排行榜，或按行业筛选','中标后按条解锁未核验的预测','拿到交付文档，决定先给谁报价'],'产出：中标方 + 需求物 + 预计进口量',pink)}
    ${role(830,8,360,'03   VALIDATOR','验证者 · 做核验',['中标后第 45 天独立采集提单','核对主体、HS、到港时间、柜量','按提单号去重，复算后签名'],'产出：可复算的公开成绩与权重',mint)}
    <text x="10" y="232" fill="#aeb9d6" font-family="Consolas, monospace" font-size="15">验证者拿什么核验</text>
    ${chip(10,246,220,'已接入','授标合同','USAspending 快照',mint)}
    ${chip(250,246,220,'已接入','授权提单','CSV 逐票比对',mint)}
    ${chip(490,246,220,'未接入','海关数据','没有实时库',grey)}
    ${chip(730,246,220,'未接入','买家反馈','没有成交回传',grey)}
    ${chip(970,246,220,'未接入','二次投标','没有中标后记录',grey)}
    <text x="10" y="362" fill="#aeb9d6" font-size="16">合同确认中标方，提单按 40 尺柜折 2 TEU 核对进口量；平台只比对字段，不证明提单真实性。</text>
    <text x="10" y="386" fill="#aeb9d6" font-size="16">缺少提单记为证据不足，不推定为零进口。</text>
    <text x="10" y="410" fill="${grey}" font-size="16">规划中：中标方自供 / 外购判断、电压与合规等企业画像。</text>
  </svg>
  <a href="#verify">进入验证中心　↗</a></div></section>`;

export const incentive=`<section class="chapter"><div class="inside">
  <div class="tag">04　/　激励与子网</div>
  <h2>成绩决定权重，权重决定奖励。</h2>
  <p>评分只看核验结果。资金流单独记账：谁付款、矿工与验证者各赚多少、储备留多少、核验后谁亏谁赚，逐笔可查。</p>
  <div class="flow">矿工密封提交 → 验证者核验 → 评分 → 权重 → 奖励　·　买家付费 70% 归矿工 / 10% 归验证者 / 20% 记储备　·　核验结果决定买家的预测价值</div>
  <div class="grid">
    <article class="card"><h3><span>01</span>单项得分</h3><p>得分 = 权重 × (2py − p²)。权重 = 顺位衰减 × 品类难度 × 合同规模。p 为置信度，y 为是否命中，高置信误判记负分。</p></article>
    <article class="card"><h3><span>02</span>奖励权重</h3><p>精度 70%、高难度命中 20%、在途信用 10%，三层各自归一后合成，按已结算任务数的平方根收敛。</p></article>
    <article class="card"><h3><span>03</span>多个验证者怎么算</h3><p>按质押 40 / 35 / 25 投票选出规范快照。支持度低于 50% 或最高并列时重采，最多 30 次后作废。各节点独立复算，结果哈希不一致即拒绝结算。</p></article>
    <article class="card"><h3><span>04</span>线索收入</h3><p>历史命中率达到 60% 收 20 积分，否则 10 积分。70% 记入矿工收入，10% 记入验证者收入，20% 记入储备。售出与否不影响评分。</p></article>
    <article class="card"><h3><span>05</span>接入 Bittensor</h3><p>当前只读 Finney 主网区块，权重向量在本地生成，netuid 为空、未广播。下一步是注册 netuid、验证者独立密钥与质押、set_weights 上链。</p></article>
    <article class="card"><h3><span>06</span>经济闭环</h3><p>买家按条付费，矿工即时获得七成，验证者一成，二成进入储备。核验后逐笔回写命中或未命中：命中是买家的预测价值，未命中是买家的实际损失。</p></article>
  </div>
  <a href="#scores">查看当前权重　↗</a></div></section>`;

let observer;
const rail=document.querySelector('#rail');
if(rail)rail.innerHTML=['首页','业务原理','三方角色','激励与子网','工作台'].map((name,index)=>
  `<button data-slide="${index}" aria-label="${name}" title="${name}"></button>`).join('');
const sections=()=>[...document.querySelectorAll('#banner,.chapter')];
document.addEventListener('click',event=>{
  const link=event.target.closest('[data-slide]');
  if(link)sections()[link.dataset.slide].scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
});
export function setupStory(){
  observer?.disconnect();
  const pages=sections();
  if(!rail||!pages.length)return;
  observer=new IntersectionObserver(entries=>{
    for(const entry of entries){
      entry.target.classList.toggle('visible',entry.isIntersecting);
      if(entry.isIntersecting)Array.from(rail.children).forEach((item,index)=>item.classList.toggle('chosen',pages[index]===entry.target));
    }
  },{rootMargin:'-32% 0px -32%'});
  pages.forEach(page=>observer.observe(page));
}
