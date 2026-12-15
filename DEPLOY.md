# Pho Thu Taw — Cloud Deploy အထောက်အကူ (ဖုန်းနဲ့လုပ်နည်း)

ဒီဖိုင်တစ်ခုတည်းကို upload မလုပ်ပါနဲ့ — ဤ folder တစ်ခုလုံးကို Render တွင် တင်ပါ။

## လုပ်ပုံ (ဖုန်း browser ဖြင့်သာ)

1. https://render.com တွင် free account တစ်ခု ဖွင့်ပါ (GitHub/Google ဖြင့် login လုပ်လို့ရသည်)
2. Dashboard တွင် **New + → Web Service** ကိုနှိပ်ပါ
3. **Build & deploy from a Git repository** ကို ရွေးပြီး GitHub repo တစ်ခုကို connect လုပ်ပါ (သို့မဟုတ် drag & drop ဖြင့် zip upload လုပ်နိုင်ပါက upload လုပ်ပါ)
4. Settings တွင် အောက်ပါတို့ကို ထည့်ပါ:
   - **Environment:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python proxy555.py`
5. **Environment Variables** အပိုင်းတွင် အောက်ပါ variables နှစ်ခုကို ထည့်ပါ (တန်ဖိုးများကို ဘယ်မှာမှ မဖော်ပြပါနှင့်):
   - `PTT555_USER` = (upstream account username)
   - `PTT555_PASS` = (upstream account password)
   - `PORT` ကို Render က auto ပေးပါသည် (ကိုယ်တိုင် မထည့်ပါနှင့်)
6. **Create Web Service** ကိုနှိပ်ပြီး deploy စောင့်ပါ (ပထမဆုံး ၂-၅ မိနစ်ကြာတတ်သည်)
7. Deploy ပြီးရင် ရလာတဲ့ လိပ်စာ (ဥပမာ `https://pho-thu-taw.onrender.com`) ကို ချတ်ထဲသို့ ပို့ပေးပါ — ကျွန်တော်က app ထဲက `ApiConfig.BASE_URL` ကို အဲ့လိပ်စာနဲ့ ချိန်းပေးပါမယ်

## အရေးကြီးချက်များ

- **`.env555` ဖိုင်ကို လုံးဝ မတင်ပါနှင့်** — ပါဝင်လာရင် Render က env vars သုံးမှာဖြစ်ပြီး ဖိုင်ပါ upload ဖြစ်သွားပါမယ်။ ဒီ zip ထဲမှာ မပါဝင်ပါ။
- **Free tier အားနည်းချက်:** 15 မိနစ် request မရှိရင် အိပ်သွားပြီး ပထမဆုံး request မှာ cold start (30-60 စက္ကန့်) ကြာတတ်ပါသည်။ `server_data.json` က container restart တိုင်း reset ဖြစ်နိုင်ပါသည် (စမ်းသတ်အဆင့်အတွက် ပြဿနာမရှိပါ)။
- **Port:** `proxy555.py` က `PORT` env var ကိုဖတ်ပါသည် (Render က ပေးသော port)။ Local တွင် `PORT` မရှိရင် 8765 သုံးပါသည်။

## စမ်းသပ်နည်း (deploy ပြီးနောက်)

Browser တွင် အောက်က လိပ်စာတွေကို ဖွင့်ကြည့်ပါ:
- `https://<သင့်-app>.onrender.com/user.html` — 200 ပြန်ရရင် server တက်နေပါပြီ
- `https://<သင့်-app>.onrender.com/api555` — JSON ထဲမှာ `livedata` matches တွေ တွေ့ရရင် upstream token ရနေပါပြီ
