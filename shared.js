const DB_KEY='phoThuTawDemo_v7';
function nowStr(){return new Date().toLocaleString('my-MM')}
// 555 API snapshot (2026-12-12 collections) — fields copied: odds, price, goalTotal, goalTotalPrice, highTax, homeUpper
const SNAPSHOT_MATCHES = [{"id": 225272, "league": "Liga Portugal 1", "home": "Gil Vicente", "homeMy": "ဂေးဗီစန်တီ", "away": "Sporting CP", "awayMy": "စပို့တင်းလစ္စဘွန်း CP", "time": "13-12-2026 03:00 AM", "startTime": "2026-12-12T20:30:00Z", "odds": 1, "price": 75, "homeUpper": false, "goalTotal": 2, "goalTotalPrice": -100, "highTax": true, "big": false, "status": "open", "result": "", "homeScore": 0, "awayScore": 0, "finished": false}, {"id": 225273, "league": "Argentine Division 1", "home": "Rosario Central", "homeMy": "ရိုစာရီယိုစန်ထရယ်", "away": "River Plate", "awayMy": "ရေဗားပလိတ်", "time": "13-12-2026 04:30 AM", "startTime": "2026-12-12T22:00:00Z", "odds": 0, "price": -55, "homeUpper": false, "goalTotal": 2, "goalTotalPrice": -20, "highTax": true, "big": false, "status": "open", "result": "", "homeScore": 0, "awayScore": 0, "finished": false}, {"id": 225274, "league": "USA Major League Soccer", "home": "New England Revolution", "homeMy": "နယူးအဂ်လန်R", "away": "Charlotte FC", "awayMy": "ချာလော့တီ FC", "time": "13-12-2026 06:00 AM", "startTime": "2026-12-12T23:30:00Z", "odds": 0, "price": -70, "homeUpper": true, "goalTotal": 3, "goalTotalPrice": 35, "highTax": true, "big": false, "status": "open", "result": "", "homeScore": 0, "awayScore": 0, "finished": false}];
function seedDB(){
 const users=[
  {id:1,username:'admin',pass:'admin123',role:'admin',credit:1000000,created:nowStr(),agent:'-',points:0},
  {id:2,username:'agent',pass:'agent123',role:'agent',credit:500000,created:nowStr(),agent:'admin',points:0},
  {id:3,username:'user1',pass:'user123',role:'user',credit:50000,created:nowStr(),agent:'agent',points:0},
  {id:5,username:'ptt0001',pass:'111111',role:'user',credit:50000,created:nowStr(),agent:'agent',points:0},
  {id:4,username:'user2',pass:'user123',role:'user',credit:20000,created:nowStr(),agent:'agent',points:0}
 ];
 return {users,matches:JSON.parse(JSON.stringify(SNAPSHOT_MATCHES)),wallet:[
   {id:1,user:'user1',by:'agent',amount:50000,type:'credit',note:'Agent ဖြည့်ပေး',date:nowStr()},
   {id:11,user:'ptt0001',by:'agent',amount:50000,type:'credit',note:'Agent ဖြည့်ပေး',date:nowStr()},
   {id:2,user:'user2',by:'agent',amount:20000,type:'credit',note:'Agent ဖြည့်ပေး',date:nowStr()},
   {id:3,user:'agent',by:'admin',amount:500000,type:'credit',note:'Admin ဖြည့်ပေး',date:nowStr()}
 ],bets:[],requests:[],logs:['555 API snapshot loaded 2026-12-12']};
}
function loadDB(){
 try{const d=JSON.parse(localStorage.getItem(DB_KEY)); if(d&&d.users&&d.matches) return d;}catch(e){}
 const s=seedDB(); localStorage.setItem(DB_KEY,JSON.stringify(s)); return s;
}
let DB=loadDB();
(function(){ try{
 if(!DB.users.find(u=>u.username==='ptt0001')){
   DB.users.push({id:5,username:'ptt0001',pass:'111111',role:'user',credit:50000,created:nowStr(),agent:'agent',points:0});
   if(!DB.wallet) DB.wallet=[];
   DB.wallet.unshift({id:11,user:'ptt0001',by:'agent',amount:50000,type:'credit',note:'Agent ဖြည့်ပေး',date:nowStr()});
   localStorage.setItem(DB_KEY,JSON.stringify(DB));
 }
}catch(e){} })();
function saveDB(){
  localStorage.setItem(DB_KEY,JSON.stringify(DB));
  // Also backup critical user data per-user for recovery
  try{
    const session = getSession();
    if(session && session.username){
      const u = session.username;
      const userBets = (DB.bets||[]).filter(b=>b.user===u);
      const userWallet = (DB.wallet||[]).filter(w=>w.user===u);
      const userInfo = DB.users.find(x=>x.username===u);
      const backup = {
        username: u,
        credit: userInfo ? userInfo.credit : 0,
        bets: userBets,
        wallet: userWallet,
        updated: Date.now()
      };
      localStorage.setItem('ptt_user_backup_'+u, JSON.stringify(backup));
    }
  }catch(e){}
}
function restoreUserBackup(u){
  try{
    const key = 'ptt_user_backup_'+u;
    const data = JSON.parse(localStorage.getItem(key)||'null');
    if(data && data.username === u){
      // Only restore if backup is newer than current local data
      const localBets = (DB.bets||[]).filter(b=>b.user===u).length;
      const localWallet = (DB.wallet||[]).filter(w=>w.user===u).length;
      const backupBets = (data.bets||[]).length;
      const backupWallet = (data.wallet||[]).length;
      if(backupBets > localBets || backupWallet > localWallet){
        // Restore from backup
        DB.bets = (DB.bets||[]).filter(b=>b.user!==u).concat(data.bets||[]);
        DB.wallet = (DB.wallet||[]).filter(w=>w.user!==u).concat(data.wallet||[]);
        const uinfo = DB.users.find(x=>x.username===u);
        if(uinfo && data.credit > 0) uinfo.credit = data.credit;
        saveDB();
        return true;
      }
    }
  }catch(e){}
  return false;
}
function fmt(n){return Number(n||0).toLocaleString()}
function getSession(){return JSON.parse(sessionStorage.getItem('ptt_session')||'null')}
function setSession(u){sessionStorage.setItem('ptt_session',JSON.stringify(u))}
function clearSession(){sessionStorage.removeItem('ptt_session')}
function curUser(){const s=getSession(); if(!s) return null; return DB.users.find(u=>u.username===s.username)||null}
// HK price (int like 55, -75) -> decimal odds for payout calc. price/100 = HK odds.
function hkToDec(price){ const hk=Number(price)/100; return hk<0 ? (1+1/Math.abs(hk)) : (1+hk); }
function decToHk(dec){ const hk=dec-1; return Math.round((hk<1? -100/hk : hk*100)); }
function hdpLabel(m){ const v=(m.odds||0)/2; return (m.homeUpper? v : -v); } // odds field: total handicap steps? display only /2 approx
function hdpText(m){ const v=hdpLabel(m); return (v>0?'+':'')+v; }
function refreshOddsDB(){
 DB.matches.filter(m=>m.status==='open').forEach(m=>{
   const jitter=()=>Math.round((Math.random()-0.5)*10);
   m.price=Math.max(-95,Math.min(95,(m.price||0)+jitter()));
   m.goalTotalPrice=Math.max(-95,Math.min(95,(m.goalTotalPrice||0)+jitter()));
 });
 DB.logs.push('555-style odds sync '+nowStr()+' - price updated');
 saveDB();
}
