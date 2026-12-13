{
  const earth = document.querySelector('#earth').getContext('2d');
  const signals = document.querySelector('#signals').getContext('2d');
  earth.scale(2, 2);
  signals.scale(2, 2);
  const tau = Math.PI * 2;
  const rad = Math.PI / 180;
  const radius = 315;
  const centerX = 490;
  const centerY = 369;
  const tilt = 16 * rad;
  let seed = 123;
  function random() {
    seed = seed * 16807 % 2147483647;
    return seed / 2147483647;
  }

  function project(lon, lat) {
    const longitude = (lon + 163) * rad;
    const latitude = lat * rad;
    const east = Math.sin(longitude) * Math.cos(latitude);
    const depth = Math.cos(longitude) * Math.cos(latitude);
    const north = Math.sin(latitude);
    return [
      centerX + radius * east,
      centerY - radius * (north * Math.cos(tilt) - depth * Math.sin(tilt)),
      north * Math.sin(tilt) + depth * Math.cos(tilt)
    ];
  }

  function glow(ctx, left, top, size, color) {
    const gradient = ctx.createRadialGradient(left,top,0,left,top,size);
    gradient.addColorStop(0,color);
    gradient.addColorStop(1,'transparent');
    ctx.fillStyle = gradient;
    ctx.fillRect(left-size,top-size,size*2,size*2);
  }

  function dot(ctx, left, top, size, color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(left,top,size,0,tau);
    ctx.fill();
  }

  for (let index=0; index<1600; index++) {
    const size = random() ** 4 * 1.25 + .25;
    earth.fillStyle = 'rgba(190,210,255,' + random() * .58 + ')';
    earth.fillRect(random()*880,random()*500,size,size);
  }
  earth.globalCompositeOperation = 'lighter';
  glow(earth,390,175,260,'#194bc3');
  glow(earth,650,228,260,'#48288c');
  for (let offset=1; offset<=46; offset++) {
    earth.beginPath();
    earth.arc(centerX,centerY,radius+offset,0,tau);
    earth.strokeStyle = 'rgba(67,117,255,' + .45*Math.exp(-offset/12) + ')';
    earth.stroke();
  }
  earth.globalCompositeOperation = 'source-over';
  const ocean = earth.createRadialGradient(centerX,centerY,0,centerX,centerY,radius);
  ocean.addColorStop(0,'#05081c');
  ocean.addColorStop(.58,'#071233');
  ocean.addColorStop(.88,'#10245a');
  ocean.addColorStop(.976,'#234cb3');
  ocean.addColorStop(1,'#86b7ff');
  dot(earth,centerX,centerY,radius,ocean);
  earth.save();
  earth.clip();
  earth.globalCompositeOperation = 'lighter';
  glow(earth,730,300,210,'#410c53');
  glow(earth,363,72,145,'#1d479d');
  earth.lineWidth = .55;
  earth.strokeStyle = '#728bfc3d';
  function gridLine(start, end, sample) {
    earth.beginPath();
    let visible = false;
    for (let value=start; value<=end; value++) {
      const [left,top,depth] = sample(value);
      if (depth>0) {
        if (visible) earth.lineTo(left,top);
        else earth.moveTo(left,top);
      }
      visible = depth>0;
    }
    earth.stroke();
  }
  for (let lat=-80; lat<=80; lat+=10) gridLine(-360,0,lon=>project(lon,lat));
  for (let lon=-180; lon<180; lon+=10) gridLine(-90,90,lat=>project(lon,lat));

  const map = document.createElement('canvas');
  map.width = 1440;
  map.height = 720;
  const mask = map.getContext('2d');
  for (const ring of land) {
    mask.beginPath();
    for (let index=0; index<ring.length; index+=2) {
      mask.lineTo((ring[index]+180)*4, (90-ring[index+1])*4);
    }
    mask.fill();
  }
  const pixels = mask.getImageData(0,0,1440,720).data;
  for (let lat=-38; lat<90; lat+=.55) {
    const step = .55 / Math.cos(lat * rad);
    for (let lon=-180; lon<180; lon+=step) {
      const [left,top,depth] = project(lon,lat);
      if (depth<0 || top>500) continue;
      const position = Math.floor((90-lat)*4)*1440+Math.floor((180+lon)*4);
      if (pixels[position*4+3]>100) {
        earth.globalAlpha = (.26+random()*.74) * Math.min(1,depth*3+.12);
        dot(earth,left,top,.55+random()*.68, left>580 ? '#9297ff' : '#75a8ff');
      } else if (random()<.48) {
        earth.globalAlpha = random()*.38;
        earth.fillStyle = '#6385ff';
        earth.fillRect(left,top,.95,.95);
      }
    }
  }
  earth.restore();
  const routes = [
    [114,22,-118,34,251], [121,31,-122,38,199],
    [139,35,-123,49,146], [105,10,-96,29,197],
    [129,35,-118,34,109], [121,14,-80,26,132],
    [103,1,-118,34,115], [139,35,-96,29,76],
    [121,31,-122,48,249], [114,22,-80,26,250],
    [153,-27,-118,34,104], [121,14,-96,29,94]
  ];
  const curves = routes.map(([fromLon,fromLat,toLon,toLat,lift],index)=>{
    const [startX,startY] = project(fromLon,fromLat);
    const [endX,endY] = project(toLon,toLat);
    const midX = (startX+endX)/2;
    const midY = Math.min(startY,endY)-lift;
    const color = index===0 ? '#ff4097' : index===1 ? '#aacaff' : '#829bff';
    earth.beginPath();
    earth.moveTo(startX,startY);
    earth.quadraticCurveTo(midX,midY,endX,endY);
    earth.strokeStyle = color;
    earth.lineWidth = index===0 ? 1.8 : 1;
    earth.globalAlpha = index<2 ? 1 : .48;
    earth.shadowColor = color;
    earth.shadowBlur = index===0 ? 16 : 6;
    earth.stroke();
    earth.shadowBlur = 0;
    earth.globalAlpha = 1;
    return {startX,startY,midX,midY,endX,endY,color};
  });
  for (const curve of curves.slice().reverse()) {
    const {startX,startY,endX,endY,color} = curve;
    for (const [left,top] of [[startX,startY],[endX,endY]]) {
      glow(earth,left,top,16,color);
      dot(earth,left,top,3.6,color);
      dot(earth,left,top,2.1,'white');
      earth.strokeStyle = color;
      earth.lineWidth = .8;
      earth.beginPath();
      earth.arc(left,top,7.5,0,tau);
      earth.stroke();
    }
  }
  function draw(time) {
    signals.clearRect(0,0,880,500);
    curves.forEach(({startX,startY,midX,midY,endX,endY,color},index)=>{
      const progress = (time/(5000+index*310)+index*.23+.36)%1;
      const rest = 1-progress;
      const left = rest*rest*startX+2*rest*progress*midX+progress*progress*endX;
      const top = rest*rest*startY+2*rest*progress*midY+progress*progress*endY;
      glow(signals,left,top,index===0?16:9,color);
      dot(signals,left,top,index===0?2.6:1.6,'#fff');
    });
  }
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let frame;
  function animate(time) {
    draw(time);
    if (!reduced.matches) frame = requestAnimationFrame(animate);
  }
  new IntersectionObserver(([entry])=>{
    cancelAnimationFrame(frame);
    if (entry.isIntersecting) animate(performance.now());
  }).observe(earth.canvas);
}
