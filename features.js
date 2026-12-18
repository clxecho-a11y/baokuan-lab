// Shared title/thumbnail feature engine (used by build script and by the page)
(function(root){
const NAMES=['習近平','川普','特朗普','張又俠','劉振立','黃仁勳','金正恩','蔡奇','李強','王滬寧','胡錦濤','胡春華','溫家寶','劉源','王毅','董軍','何衛東','苗華','李尚福','魏鳳和','丁薛祥','李希','趙樂際','韓正','曾慶紅','賈慶林','江澤民','朱鎔基','李克強','彭麗媛','習明澤','習遠平','王岐山','薄熙來','秦剛','陳吉寧','沈曉明','黃奇帆','王莉霞','李源潮','孫春蘭','楊蘭蘭','楊瀾瀾','梁傑財','馬斯克','盧比奧','萬斯','拜登','普京','普丁','澤倫斯基','哈梅內伊','內塔尼亞胡','高市早苗','賴清德','鄭麗文','蔣萬安','沈伯洋','柯文哲','馬英九','韓國瑜','黎智英','李家超','任正非','孟晚舟','馬雲','巴菲特','蘇姿豐','趙薇','劉亦菲','鞏俐','鄭爽','楊穎','范冰冰','李湘','張雪峰','蔡霞','盛雪','王小洪','石泰峰','張升民','陳全國','葉寒冰','劉國中','何立峰','李干傑','袁家軍','陳敏爾','黃坤明','陳志','胡錫進','周子瑜','梅西','趙小蘭','麥康奈爾','曹興誠','吳克群','毛澤東','鄧小平','周恩來','任志強','張德江','栗戰書','王洪文','莫迪','安華','李在明','石破茂','岸田'];
const URGENT=['突發','突传','驚傳','官宣','獨家','爆料','曝光','內幕','真相','快訊','重磅','最新','緊急','刚刚','剛剛','實錘','坐實'];
const HARD=['落馬','被抓','被查','抄家','清洗','身亡','死亡','去世','猝死','殉','下台','辭職','認罪','逮捕','處決','被捕','被殺','槍決','軟禁','留置','失聯','被拘','判刑','死緩','無期','開鍘','被斬','斬'];
const CONFLICT=['卻','竟','反而','打臉','翻車','大反轉','反轉','對決','惹惱','開火','怒批','怒斥','撕破臉','攤牌','決裂','內鬥','惡鬥','火拼','對嗆','對吵','反擊','反撲','逼宮','叫板'];
const SUSPENSE=['什麼信號','什麼','為何','為什麼','怎麼','如何','到底','誰','哪','真相','背後','暗藏','秘密'];
const TIRED=['藏玄機','有玄機','最新講話'];
const EXPLAIN=['分鐘看懂','分鐘看完','一次看懂','解析','分析','解讀','詳解','科普','回顧'];
const INTL_END=['國際關係','美中關係','全球格局','世界格局','國際格局','國際社會','全球震動','震驚世界','全世界'];
const TOPICS=[
 ['中共高層／權鬥',['習近平','政治局','中南海','常委','二十一大','四中','五中','權鬥','清洗','接班','胡錦濤','胡春華','溫家寶','蔡奇','李強','王滬寧','丁薛祥','曾慶紅','賈慶林','太子','紅二代','元老','中紀委','落馬','被查']],
 ['軍隊',['張又俠','劉振立','軍委','解放軍','軍隊','戰區','董軍','何衛東','苗華','軍報','82軍','防長','兵變','軍變','武統','劉源','張升民']],
 ['美中／川普',['川普','特朗普','白宮','國會','參議院','眾議院','關稅','盧比奧','萬斯','川習','訪美','G20','美國']],
 ['科技／黃仁勳',['黃仁勳','英偉達','輝達','Nvidia','晶片','芯片','AI','台積電','華為','任正非','馬斯克']],
 ['台灣',['台灣','台北','蔣萬安','沈伯洋','賴清德','鄭麗文','國民黨','民進黨','九合一','藍營','綠營','兩岸','台海']],
 ['社會案件／民生',['梁傑財','命案','遇害','殺','搶劫','地鐵','法拉盛','爆炸','火災','泥石流','失蹤','器官','養老金','房地產','房市','失業','外賣']],
 ['娛樂明星',['明星','女星','影后','頂流','跑男','片酬','熱搜','劉亦菲','鞏俐','鄭爽','楊穎','趙薇','李湘','楊蘭蘭','楊瀾瀾','內娛','網紅']],
 ['國際戰爭',['伊朗','以色列','俄烏','烏克蘭','普京','普丁','澤倫斯基','哈梅內伊','北約','戰爭','空襲','導彈','金正恩','朝鮮']],
 ['經濟財經',['經濟','股市','股票','美元','人民幣','黃金','金銀','債務','銀行','巴菲特','通縮','財報','市值']],
 ['預言命理',['預言','推背圖','命理','風水','天象','白天見月','帕克','天意']],
];
function clean(t){ // strip hashtags, channel suffix after last ｜ when it looks like a show tag, dates
 let s=t.replace(/#[^\s#｜|]+/g,' ').replace(/[【\[]?\d{1,2}[./]\d{1,2}(?:[./]\d{2,4})?[】\]]?/g,' ').replace(/\b20\d\d[./-]?\d{0,2}[./-]?\d{0,2}\b/g,' ');
 return s.replace(/\s+/g,' ').trim();}
function mainPart(t){const c=clean(t);const parts=c.split(/[｜|]/).map(x=>x.trim()).filter(Boolean);if(!parts.length)return c;
 // main = longest part
 return parts.reduce((a,b)=>b.length>a.length?b:a,'');}
function hanLen(s){return (s.match(/[\u4e00-\u9fff\u3400-\u4dbfA-Za-z0-9]/g)||[]).length}
function has(s,arr){return arr.filter(w=>s.includes(w))}
function norm(t){return String(t||'').replace(/臺/g,'台').replace(/裏/g,'裡').replace(/爲/g,'為')}
function features(title){
 title=norm(title);const m=mainPart(title);const s=m;const L=hanLen(s);
 const segs=s.split(/[；;／/]/).map(x=>x.trim()).filter(x=>hanLen(x)>=2);
 const clauses=s.split(/[，,。！!？?；;：:／/、\s]+/).filter(x=>hanLen(x)>=2);
 const names=has(s,NAMES);
 const firstName=names.length?Math.min(...names.map(n=>s.indexOf(n))):-1;
 const q=(s.match(/[？?]/g)||[]).length, ex=(s.match(/[！!]/g)||[]).length;
 const topics=TOPICS.filter(([n,ws])=>ws.some(w=>s.includes(w))).map(([n])=>n);
 const f={
  len:L, segs:segs.length, clauses:clauses.length,
  q: q>0, ex: ex>0, qex: /[？?][！!]|[！!][？?]/.test(s),
  num: /\d|[一二三四五六七八九十百千萬億兩]+(?:大|個|名|位|支|類|種|次|年|天|小時|人|國|城|萬|億)/.test(s),
  nameAny: names.length>0, nameFirst: firstName>=0 && firstName<=3, names,
  who: /誰/.test(s), whoEnd: /誰[^，。！？?!]{0,10}[？?]?[！!]?\s*$/.test(s)||/誰[^，,]{0,8}[？?]/.test(s),
  urgent: has(s,URGENT).length>0, hard: has(s,HARD).length>0, conflict: has(s,CONFLICT).length>0,
  notAbutB: /不是.{1,12}[，,]?\s*(?:是|而是).{1,12}/.test(s),
  fate: /下場|現世報/.test(s), control: /壓不住|防不住|頂不住|被壓得死死|瞞不住|捂不住/.test(s),
  chain: segs.length>=3, tired: has(s,TIRED).length>0, explain: has(s,EXPLAIN).length>0,
  intlEnd: INTL_END.some(w=>s.slice(-10).includes(w)),
  live: /LIVE|直播|live/i.test(title)&&!/直播精華|精華版/.test(title), digest: /精華/.test(title),
  emoji: /\p{Extended_Pictographic}/u.test(title),
  rumor: /傳|網傳|疑|恐|或將|驚傳/.test(s),
  quote: /「[^」]{1,20}」|“[^”]{1,20}”/.test(s),
  topics, mainText:s
 };
 return f;}
const FEATURE_LABELS={
 q:'有問號',ex:'有驚嘆號',qex:'問號＋驚嘆號',num:'有數字',nameAny:'有具體人名',nameFirst:'人名放最前面',who:'用「誰」',
 urgent:'突發／獨家／曝光類詞',hard:'硬動作（落馬、被抓、身亡…）',conflict:'衝突反差詞',notAbutB:'「不是A，是B」',fate:'下場／現世報',control:'壓不住／瞞不住',
 chain:'用；或／串 3 個以上話題',tired:'疲乏詞（藏玄機…）',explain:'解說型（N分鐘看懂、解析）',intlEnd:'收在國際大詞',emoji:'有表情符號',rumor:'傳聞語氣（傳、疑、恐）',quote:'引號引語'};
root.TF={norm,features,mainPart,clean,hanLen,NAMES,TOPICS,FEATURE_LABELS,HARD,CONFLICT,URGENT};
})(typeof window!=='undefined'?window:globalThis);
