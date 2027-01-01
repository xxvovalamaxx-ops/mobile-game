const fs=require('fs'); for (const d of ['blind','blindkey','blind2','blind2key']) fs.mkdirSync('out/'+d,{recursive:true}); const { Lives } = require('../lives.js');
for (const [who,s0] of [['p',11],['q',222],['s',3333]]) {
  const r=Lives.rng(s0); const homes=[]; for(let i=0;i<8;i++) homes.push(...Lives.build(s0*100+i,3).flats);
  const use=r.shuffle(homes.filter(f=>f.finds.filter(x=>x.fact!=='neighbour').length>=10)); const chosen=use.slice(0,12), rest=use.slice(12);
  const kinds=r.shuffle([1,1,1,1,1,1,0,0,0,0,0,0]); let text='', key=[];
  chosen.forEach((f,i)=>{ let fs_=f.finds.filter(x=>x.fact!=='neighbour');
    if(!kinds[i]) { const from=r.shuffle(rest); fs_=fs_.map((x,k)=>{ for(const g of from.slice(k*3).concat(from)){ const c=g.finds.filter(y=>y.fact===x.fact); if(c.length) return r.pick(c);} return x; }); }
    fs_=r.shuffle(fs_).slice(0,12);
    text+=`\nLIST ${i+1}\n`+fs_.map(x=>`- ${x.what} (${{living:'living room',bed:'bedroom',bath:'bathroom',child:'child\'s room'}[x.room]||x.room}, ${x.place})`).join('\n')+'\n'; key.push(kinds[i]?'real: '+Lives.line(f):'shuffled'); });
  fs.writeFileSync('out/blind/'+who+'.txt',text); fs.writeFileSync('out/blindkey/'+who+'.txt',key.map((k,i)=>(i+1)+' '+k).join('\n'));
}
