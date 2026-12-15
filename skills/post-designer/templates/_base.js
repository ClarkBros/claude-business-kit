(function(){
var art=document.getElementById('art'),stage=document.getElementById('stage'),size=document.body.dataset.size;
var W=art.offsetWidth,H=art.offsetHeight,exporting=location.hash==='#export';
if(exporting)document.documentElement.classList.add('export');
function over(e){var c=e.firstElementChild||e;return c.offsetHeight>e.clientHeight+1||c.offsetWidth>e.clientWidth+1||c.scrollWidth>e.clientWidth+1}
/* data-fit="smallest,biggest": the biggest type that fits its box without cutting words */
function fit(){art.style.transform='none';
 art.querySelectorAll('[data-fit]').forEach(function(e){var r=e.dataset.fit.split(',').map(Number),lo=r[0],hi=r[1];
  for(var i=0;i<14;i++){var m=(lo+hi)/2;e.style.fontSize=m+'px';if(over(e))hi=m;else lo=m}
  e.style.fontSize=Math.floor(lo)+'px'});view()}
function view(){if(exporting){art.style.transform='none';return}
 var k=Math.min(1,(innerWidth-24)/W,(innerHeight-94)/H);if(size==='letter'||size==='a4'||innerWidth<700)k=Math.min(1,(innerWidth-24)/W);
 art.style.transform='scale('+k+')';stage.style.cssText='width:'+W*k+'px;height:'+H*k+'px;margin:12px auto 90px'}
addEventListener('resize',view);
(document.fonts?Promise.all(Array.from(document.fonts).map(function(f){return f.load().catch(function(){})})):Promise.resolve()).then(function(){
 return Promise.all([].map.call(art.querySelectorAll('img'),function(i){return i.decode?i.decode().catch(function(){}):0}))}).then(function(){fit();window.ready=true});
document.getElementById('save').onclick=function(){
 var msg=document.getElementById('msg'),k=size==='letter'||size==='a4'?2:1;msg.textContent='Working...';
 var c=art.cloneNode(true);c.style.transform='none';
 var css=[].map.call(document.querySelectorAll('style'),function(s){return s.textContent}).join('\n');
 var box=document.createElement('div');box.setAttribute('xmlns','http://www.w3.org/1999/xhtml');box.className=document.body.className;
 var st=document.createElement('style');st.textContent=css.replace(/:root/g,':root,.wrap');box.appendChild(st);box.appendChild(c);box.classList.add('wrap');
 box.style.cssText='width:'+W+'px;height:'+H+'px;background:none';
 var x=new XMLSerializer().serializeToString(box);
 var svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+W*k+'" height="'+H*k+'" viewBox="0 0 '+W+' '+H+'"><foreignObject width="'+W+'" height="'+H+'">'+x+'</foreignObject></svg>';
 var i=new Image();
 i.onload=function(){setTimeout(function(){try{var v=document.createElement('canvas');v.width=W*k;v.height=H*k;v.getContext('2d').drawImage(i,0,0,W*k,H*k);
  v.toBlob(function(b){var a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=document.body.dataset.name+'.png';a.click();msg.textContent='Saved. Look in your downloads.'},'image/png')}
  catch(e){msg.textContent='This browser will not save it. Open this page in Chrome, or take a screenshot.'}},300)};
 i.onerror=function(){msg.textContent='This browser will not save it. Open this page in Chrome, or take a screenshot.'};
 i.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg)};
})();
