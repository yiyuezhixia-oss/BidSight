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
const mint='#5ae9c4',pink='#ff4495';
export const diagrams=`<section class="chapter">
  <div class="inside"><div class="tag">02　/　PREDICTION FLOW</div>
  <h2>预测先保密，成绩后公开。</h2>
  <p>矿工在中标前提交。中标后买家按品类解锁。满 45 天，所有预测进入核验。</p>
  <svg viewBox="0 0 1190 336" role="img" aria-label="矿工提交、加密存证、中标后买家解锁、到期公开，历史成绩供下次选购参考">
    ${wire('M242 118H326')}${wire('M558 118H642',pink,1.6)}${wire('M874 118H958',mint,.8)}
    ${wire('M1074 184V247Q1074 269 1052 269H780Q758 269 758 247V184',mint)}
    ${node(10,52,'01   MINER','矿工提交','企业 · 需求物 · 进口量')}
    ${node(326,52,'02   COMMIT','签名存证','提交后锁定原始预测')}
    ${node(642,52,'03   MARKET','买家解锁','中标后 · 待核验',pink)}
    ${node(958,52,'04   DAY 45','公开核验','全部预测按结果计分',mint)}
    <text x="916" y="310" fill="${mint}" font-size="17" text-anchor="middle">按历史成绩筛选预测者</text>
  </svg>
  <a href="#tasks">以矿工身份提交预测　↗</a></div></section>
  <section class="chapter"><div class="inside">
  <div class="tag">03　/　EVIDENCE MATCHING</div>
  <h2>这批货，真的进口了吗？</h2>
  <p>合同确认中标方，提单核对进口量。缺少提单时，保留「证据不足」的结论。</p>
  <svg viewBox="0 0 1190 396" role="img" aria-label="授标合同和授权提单分别输入验证器，匹配企业、品类和时间后对照预测">
    ${wire('M280 104C375 104 342 198 442 198')}${wire('M280 290C375 290 342 198 442 198',pink,1.2)}
    ${wire('M710 198H894',mint,.4)}
    ${node(10,38,'01   AWARD','授标合同','合同编号 · 中标企业','#839dff',270)}
    ${node(10,224,'02   BILL OF LADING','授权提单','进口商 · HS · 到港日',pink,270)}
    ${node(442,132,'03   VALIDATOR','核对并去重','企业 × 品类 × 时间窗口','#839dff',268)}
    ${node(894,132,'04   RESULT','比对进口档位','一致 · 冲突 · 证据不足',mint,292)}
    <text x="801" y="174" fill="${mint}" text-anchor="middle" font-size="16">折算 TEU</text>
  </svg>
  <a href="#evidence">用真实合同核对提单　↗</a></div></section>`;

let observer;
const rail=document.querySelector('#rail');
rail.innerHTML=['首页','预测交付','证据比对','工作台'].map((name,index)=>
  `<button data-slide="${index}" aria-label="${name}" title="${name}"></button>`).join('');
const sections=()=>[...document.querySelectorAll('#banner,.chapter')];
document.addEventListener('click',event=>{
  const link=event.target.closest('[data-slide]');
  if(link)sections()[link.dataset.slide].scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
});
export function setupStory(){
  observer?.disconnect();
  const pages=sections();
  observer=new IntersectionObserver(entries=>{
    for(const entry of entries){
      entry.target.classList.toggle('visible',entry.isIntersecting);
      if(entry.isIntersecting)Array.from(rail.children).forEach((item,index)=>item.classList.toggle('chosen',pages[index]===entry.target));
    }
  },{rootMargin:'-32% 0px -32%'});
  pages.forEach(page=>observer.observe(page));
}
