/* Gemeinsame Helfer: Sound-Auswahl (Reihenfolge) in localStorage */
const Sel = {
  get(){ try{ return JSON.parse(localStorage.getItem('wz_sel')||'[]'); }catch(e){ return []; } },
  set(a){ localStorage.setItem('wz_sel', JSON.stringify(a)); },
  toggle(id,on){ let a=this.get().filter(x=>x!==id); if(on) a.push(id); this.set(a); },
};
function esc(s){ return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
