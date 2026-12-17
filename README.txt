TechPrice HK（科格價）部署說明

我已經將網頁改名為 index.html，並加上基本 SEO Meta 標籤、robots.txt 同 sitemap.xml。

【最快免費部署方法（約 1–2 分鐘）】
1. 解壓呢個 ZIP 檔案，你會見到 techprice_deploy 資料夾（入面有 index.html）。
2. 方法 A — Netlify Drop（免寫指令，最快試用）：
   - 前往 https://app.netlify.com/drop
   - 直接將包含 index.html 嘅資料夾拖放上去
   - 完成後即刻會有一條 https://xxx.netlify.app 網址，手機電腦都開到！
3. 方法 B — Cloudflare Pages（長期免費、速度快）：
   - 登入 Cloudflare Dashboard > Workers & Pages > Create > Pages > Upload assets
   - 上載資料夾即可發布。
4. 方法 C — Vercel / GitHub Pages：
   - 上載到 GitHub repo 後連接 Vercel，會自動生成正式網址。

【如果想 Google 搵到你嘅網站】
- 取得正式網址（或綁定自訂域名）後，記得將 robots.txt 同 sitemap.xml 入面嘅 your-domain.com 換成你嘅實際網址。
- 前往 Google Search Console 新增網站並提交 sitemap.xml，Google 就會開始收錄。
