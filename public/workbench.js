document.body.classList.add('portal');
const role = document.body.dataset.role || 'miner';
const config = {
  miner: {tag: 'MINER / 贡献者工作台', title: '矿工预测工作台', text: '在中标公告前提交密封预测。提交后签名锁定，核验结束后按真实成绩参与权重计算。', pages: ['tasks', 'scores']},
  validator: {tag: 'VALIDATOR / 验证者工作台', title: '验证者工作台', text: '核对真实中标合同与提单记录，按多数快照复算矿工成绩，输出可复核的结算报告。', pages: ['verify', 'evidence', 'scores']}
}[role];

const header = document.querySelector('header .row');
if (header) {
  header.innerHTML = `<a class="brand" href="index.html"><img src="mark.svg" width="32" alt="">BidSight</a>
    <nav>${config.pages.map(page => `<a href="index.html#${page === 'verify' ? 'verify' : page}">${{tasks:'预测任务',scores:'公开成绩',verify:'验证中心',evidence:'中标数据'}[page]}</a>`).join('')}</nav>
    <a class="back" href="index.html">← 返回买家首页</a><div class="account" id="account">本地工作台</div>`;
}

const banner = document.getElementById('banner');
if (banner) banner.remove();
const rail = document.getElementById('rail');
if (rail) rail.remove();
const main = document.getElementById('main');
if (main) {
  const hero = document.createElement('section');
  hero.className = 'hero';
  hero.innerHTML = `<div class="tag">${config.tag}</div><h1>${config.title}</h1><p>${config.text}</p>`;
  main.before(hero);
  main.innerHTML = `<section class="chapter visible"><div class="inside">
    <div class="tag">${role === 'miner' ? 'READY' : 'VERIFY'}</div>
    <h2>${role === 'miner' ? '预测任务已就绪' : '验证任务已就绪'}</h2>
    <p>${role === 'miner' ? '正在同步本机账本与真实中标合同，任务列表会在数据就绪后直接出现。' : '正在同步 USAspending 合同与提单核验规则，验证中心会在数据就绪后直接出现。'}</p>
    <div class="stats"><article class="card"><p>数据源</p><b>USAspending<em>已接入</em></b></article><article class="card"><p>账本</p><b>本地后端<em>已接入</em></b></article></div>
  </div></section>`;
}

const start = () => {
  const hash = location.hash.slice(1);
  if (!config.pages.includes(hash.split('/')[0])) location.hash = config.pages[0];
};
addEventListener('DOMContentLoaded', start);
start();
import('./app.js');
