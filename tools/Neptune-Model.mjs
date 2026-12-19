// Infinite Floppy v0.1 | Design oracle only. Run with node Neptune-Model.mjs.
// Every edge is one successful world action. Read-only commands are omitted.
import assert from 'node:assert/strict';
const edges = [];
function link(a,dir,b,gate='') {
  edges.push([a,'go '+dir,b,gate],[b,'go '+({north:'south',east:'west'})[dir],a,gate]);
}
link('deck','north','hub');
link('shop','east','hub');
link('shop','north','power');
link('hub','east','med','online');
link('med','north','bunks');
link('hub','north','radio','online');
link('radio','north','array','decoded');
link('deck','east','dock','aligned');

// room, command, required facts, new fact. Inventory is abstracted as milestones.
const rules = [
 ['deck','read terminal','','warning'],
 ['shop','take jumper','','jumper'],
 ['power','examine diagram','','circuit'],
 ['power','use jumper on bypass','jumper circuit','bypass'],
 ['power','pull breaker','bypass','online'],
 ['med','talk to elena','','request'],
 ['med','tell elena about warning','request warning','confided'],
 ['bunks','read log','','phrase'],
 ['med','ask elena about lullaby','phrase request','verified'],
 ['med','take key','verified','key'],
 ['radio','listen to recorder','','echo'],
 ['radio','use key on console','key','unlocked'],
 ['radio','reverse loop','unlocked echo warning','decoded'],
 ['array','examine beacon','','bearing'],
 ['array','set dish to 217','bearing','aimed'],
 ['array','lock dish','aimed','aligned'],
 ['dock','read manifest','','manifest'],
 ['dock','signal tug','manifest','!rescue'],
 ['dock','launch shuttle','manifest','!escape'],
 ['radio','broadcast evidence','manifest aligned','!expose']
];
const ends=['!rescue','!escape','!expose'];
const start='deck|';
const graph=new Map(), paths=new Map([[start,[]]]);
for(const [state,path] of paths){
  const [room,bits]=state.split('|'), facts=bits?bits.split(','):[];
  const ok=req=>!req||req.split(' ').every(x=>facts.includes(x));
  const next=new Map();
  function add(cmd,to){
    assert(!next.has(cmd)); next.set(cmd,to);
    if(!paths.has(to)) paths.set(to,[...path,cmd]);
  }
  if(!room.startsWith('!')){
    for(const [a,cmd,b,g] of edges) if(a===room&&ok(g)) add(cmd,b+'|'+bits);
    for(const [a,cmd,g,f] of rules) if(a===room&&ok(g)&&!ok(f))
      add(cmd,f.startsWith('!')?f:room+'|'+[...facts,f].sort().join(','));
  }
  graph.set(state,next);
}
const reverse=new Map([...graph.keys()].map(s=>[s,[]]));
for(const [s,out] of graph) for(const t of out.values()) reverse.get(t).push(s);
for(const end of ends){
  const seen=new Set([end]);
  for(const s of seen) for(const p of reverse.get(s)) seen.add(p);
  assert([...graph.keys()].every(s=>s.startsWith('!')||seen.has(s)));
  if (import.meta.main) console.log(end,paths.get(end).length,paths.get(end).join(' → '));
}
if (import.meta.main) console.log(graph.size-ends.length,'nonterminal states. All retain all three endings.');

// Read-only inputs to the independent runtime comparison. No engine imports.
export { graph, paths };
