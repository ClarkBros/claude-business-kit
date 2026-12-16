(function(){
var all=[].slice.call(document.querySelectorAll('.s')),W=all[0].offsetWidth,H=all[0].offsetHeight,m=location.hash.match(/^#export(?:-(\d+))?/);
if(m){document.documentElement.classList.add('export');if(m[1])document.querySelectorAll('.wrap').forEach(function(w,i){if(i+1!=m[1])w.style.display='none'})}
function over(e){var c=e.firstElementChild;return c.offsetHeight>e.clientHeight+1||c.scrollWidth>e.clientWidth+1}
/* data-fit="smallest,biggest": the biggest type that fits its box without cutting a word */
function fit(){document.querySelectorAll('[data-fit]').forEach(function(e){var r=e.dataset.fit.split(',').map(Number),lo=r[0],hi=r[1];
 for(var i=0;i<13;i++){var q=(lo+hi)/2;e.style.fontSize=q+'px';if(over(e))hi=q;else lo=q}lo=Math.floor(lo);e.style.fontSize=lo+'px';
 if(last(e)<.36)for(i=lo*.96;i>Math.max(r[0],lo*.76);i*=.96){e.style.fontSize=i+'px';if(last(e)>=.36)return}e.style.fontSize=lo+'px'})}
/* how wide the last line is next to the widest one. A small word alone looks like a mistake */
function last(e){var g=document.createRange(),m={};g.selectNodeContents(e.firstElementChild);[].forEach.call(g.getClientRects(),function(q){if(q.width<2)return;var y=(q.top+q.bottom)/2,k=Object.keys(m).find(function(z){return Math.abs(z-y)<q.height*.4});k=k||y;m[k]=m[k]||[1e9,-1e9];m[k][0]=Math.min(m[k][0],q.left);m[k][1]=Math.max(m[k][1],q.right)});
 var w=Object.keys(m).map(Number).sort(function(a,b){return a-b}).map(function(k){return m[k][1]-m[k][0]});return w.length<2?1:w[w.length-1]/Math.max.apply(0,w)}
function view(){if(m)return;var k=Math.min(1,(innerWidth-28)/W,innerWidth>900?.42:1);document.documentElement.style.setProperty('--k',k)}
addEventListener('resize',view);
Promise.all(Array.from(document.fonts).map(function(f){return f.load().catch(function(){})})).then(function(){
 return Promise.all([].map.call(document.images,function(i){return i.decode?i.decode().catch(function(){}):0}))}).then(function(){fit();view();window.ready=true});
var msg=document.getElementById('msg');
function png(s){return new Promise(function(ok,no){var c=s.cloneNode(true);c.style.transform='none';
 var box=document.createElement('div');box.setAttribute('xmlns','http://www.w3.org/1999/xhtml');
 var st=document.createElement('style');st.textContent=document.querySelector('style').textContent.replace(/:root/g,':root,.root');box.appendChild(st);box.appendChild(c);box.className='root';
 var x=new XMLSerializer().serializeToString(box);
 var i=new Image();i.onload=function(){setTimeout(function(){try{var v=document.createElement('canvas');v.width=W;v.height=H;v.getContext('2d').drawImage(i,0,0);v.toBlob(function(b){b?ok(b):no()},'image/png')}catch(e){no(e)}},250)};i.onerror=no;
 i.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'+H+'"><foreignObject width="100%" height="100%">'+x+'</foreignObject></svg>')})}
document.getElementById('save').onclick=async function(){this.disabled=true;try{for(var n=0;n<all.length;n++){msg.textContent='Saving '+(n+1)+' of '+all.length;var b=await png(all[n]),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=('0'+(n+1)).slice(-2)+'.png';a.click();await new Promise(function(r){setTimeout(r,500)})}msg.textContent='Saved. Look in your downloads.'}catch(e){msg.textContent='This browser will not save them. Open this page in Chrome, or take screenshots.'}this.disabled=false};
})();
