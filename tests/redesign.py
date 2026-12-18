"""Run on a disposable loopback origin only. ROOTLOG_BROWSER_PATH optionally selects Chromium."""
from pathlib import Path
from io import BytesIO
import base64, functools, http.server, json, os, re, shutil, subprocess, tempfile, threading
from urllib.parse import parse_qs, urlsplit
from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

repo=Path(__file__).resolve().parents[1]
base='4a505244976e0e00b361c37393c209521ff46467'
files=('index.html','sw.js','manifest.json','icon.png')
image=BytesIO()
# Original illustrative specimen used only in the disposable test.
sample=Image.new('RGB',(440,330),(31,43,38))
draw=ImageDraw.Draw(sample)
draw.ellipse((96,37,344,285),outline=(65,85,72),width=2)
for path in ([(213,224),(219,149),(203,110),(190,95)],[(222,166),(250,119),(280,104)],
             [(206,142),(170,121),(150,122)],[(225,181),(261,153),(289,151)],
             [(209,137),(227,106),(228,84)]):
    draw.line(path,fill=(166,155,117),width=6,joint='curve')
for x,y in [(190,95),(203,109),(280,104),(267,110),(150,122),(163,117),(289,151),(276,150),(228,84),(227,102)]:
    draw.ellipse((x-14,y-6,x+12,y+5),fill=(139,166,112),outline=(184,197,140))
draw.ellipse((160,168,278,266),fill=(133,124,91),outline=(190,172,129),width=2)
for x,y in [(176,190),(181,222),(199,181),(231,183),(247,194),(256,221),(220,248),(196,239),(212,208),(229,225)]:
    draw.line([(x,y),(x+5,y+10),(x-2,y+17)],fill=(107,100,77),width=2)
draw.polygon([(145,243),(294,243),(275,298),(166,298)],fill=(64,76,66),outline=(129,145,125),width=2)
draw.ellipse((144,233,295,254),fill=(74,81,65),outline=(123,138,111),width=2)
draw.ellipse((168,173,268,248),fill=(145,132,97),outline=(173,159,119),width=2)
for x in range(180,257,15):
    draw.arc((x-19,184,x+22,248),0,270,fill=(124,113,86),width=2)
sample.save(image,format='JPEG',quality=88)
photo='data:image/jpeg;base64,'+base64.b64encode(image.getvalue()).decode()
legacy=[
    dict(name='パキプス 10号',species='パキプス',mode='発根管理',start='2026-08-01',interval='7',temp='27.5',humidity='70',method='水耕',note='根を確認',water='2026-11-02',logs=[dict(date='2026-11-02',text='水やり'),dict(date='2026-11-04',text='発根を確認')],photo=photo,nativeWeatherSite=dict(label='トゥリアラ、マダガスカル',lat=-23.35,lon=43.67)),
    dict(name='フォルモサ',species='Fouquieria formosa',mode='実生管理',start='2026-09-02',interval='7',sown='10',sprouted='2',logs=[]),
    dict(name='亀甲竜',reading='きっこうりゅう',mode='休眠管理',start='2026-09-02',interval='7',logs=[]),
    dict(name='アデニウム',mode='通常育成',start='2026-09-02',interval='7',logs=[]),
]
forecast=dict(timezone_abbreviation='GMT+3',current=dict(time='2026-12-19T13:00',
    temperature_2m=29,relative_humidity_2m=77,weather_code=1,precipitation=0.5),daily=dict(
    time=['2026-12-19','2026-12-20','2026-12-21'],weather_code=[0,1,2],
    temperature_2m_min=[23,23,21],temperature_2m_max=[30,None,28],precipitation_sum=[0,1.2,None]))
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        super().end_headers()
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    site=Path(tmp)/'root-log';site.mkdir()
    for name in files:
        (site/name).write_bytes(subprocess.check_output(['git','show',f'{base}:{name}'],cwd=repo))
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=tmp))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/root-log/'
    browser=pw.chromium.launch(executable_path=os.environ.get('ROOTLOG_BROWSER_PATH'),args=['--no-sandbox','--disable-gpu'])
    c=browser.new_context(viewport=dict(width=390,height=844),device_scale_factor=2,is_mobile=True,has_touch=True,locale='ja-JP',timezone_id='Asia/Tokyo',accept_downloads=True)
    reqs=[];errors=[]
    def weather(route):
        reqs.append(parse_qs(urlsplit(route.request.url).query))
        route.fulfill(json=forecast,headers={'access-control-allow-origin':'*'})
    c.route('https://api.open-meteo.com/**',weather)
    p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('dialog',lambda d:d.accept('テスト日誌') if d.type=='prompt' else d.accept())
    p.goto(url)
    keys=lambda: p.evaluate("Object.fromEntries(Object.entries(localStorage))")
    p.evaluate("""d=>{localStorage.setItem('rootlog-v1',JSON.stringify(d));localStorage.setItem('rootlog-view-sort','species')}""",legacy)
    p.reload()
    expect(p.locator('.version')).to_have_text('v0.6')
    p.wait_for_function('navigator.serviceWorker.controller !== null')
    before=keys()
    for name in files:shutil.copy2(repo/name,site/name)
    p.evaluate("async()=> (await navigator.serviceWorker.ready).update()")
    p.wait_for_function("caches.has('rootlog-shell-v0.7')")
    p.reload()
    expect(p.locator('.version')).to_have_text('v0.7')
    assert keys()==before and not reqs
    expect(p.locator('#stats b')).to_have_text(['4','1','1','1'])
    expect(p.locator('#env-summary')).to_contain_text('27.5℃')
    expect(p.locator('.plant-card')).to_have_count(4)
    expect(p.locator('.plant-card img')).to_have_count(1)
    for width in (320,390,430,768):
        p.set_viewport_size(dict(width=width,height=844))
        assert p.evaluate("document.documentElement.scrollWidth===innerWidth")
        assert p.evaluate("Array.from(document.querySelectorAll('.plant-grid')).every(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length===2)")
    p.set_viewport_size(dict(width=390,height=844))
    shots=os.environ.get('ROOTLOG_PREVIEW_DIR')
    if shots:
        shots=Path(shots);shots.mkdir(parents=True,exist_ok=True)
        p.locator('#plant-sort').select_option('registered')
        p.evaluate('scrollTo(0,0)')
        p.screenshot(path=shots/'ROOT LOG - ホーム.png',animations='disabled')
    p.locator('#plant-search').fill('フぉる')
    expect(p.locator('.plant-card')).to_have_count(1)
    p.locator('#plant-search').fill('')
    p.locator('#plant-sort').select_option('name')
    expect(p.locator('.plant-card strong')).to_have_text(['アデニウム','亀甲竜','パキプス 10号','フォルモサ'])
    assert keys()['rootlog-v1']==before['rootlog-v1']
    def card(name):return p.locator('.plant-card').filter(has_text=name)
    card('パキプス 10号').click()
    expect(p.locator('.detail-image')).to_be_visible()
    if shots:p.screenshot(path=shots/'ROOT LOG - 個体カルテ.png',animations='disabled')
    expect(p.locator('.plant-detail')).to_contain_text('発根を確認')
    expect(p.locator('.plant-detail')).to_contain_text('2026-11-02')
    p.get_by_role('button',name='原生地の天気',exact=True).click()
    expect(p.locator('#wx-now')).to_contain_text('0.5 mm')
    expect(p.locator('#wx-days li')).to_have_count(3)
    expect(p.locator('.wx-chart')).to_have_count(2)
    assert p.locator('.wx-chart circle').count()==7
    assert len(reqs)==1 and reqs[0]['latitude']==['-23.35']
    assert 'パキプス' not in str(reqs)
    if shots:p.screenshot(path=shots/'ROOT LOG - 原生地気象.png',animations='disabled')
    p.locator('#wx-close').click()
    assert keys()['rootlog-v1']==before['rootlog-v1']
    p.get_by_role('button',name='水やり記録').click()
    expect(p.locator('#save-status')).to_contain_text('保存しました')
    p.get_by_role('button',name='日誌追加').click()
    expect(p.locator('.plant-detail')).to_contain_text('テスト日誌')
    p.get_by_role('button',name='編集',exact=True).click()
    p.get_by_label('メモ',exact=True).fill('変更したメモ')
    p.get_by_role('button',name='保存',exact=True).click()
    expect(p.locator('.plant-detail')).to_contain_text('変更したメモ')
    changed=json.loads(keys()['rootlog-v1'])
    assert changed[1:]==legacy[1:] and changed[0]['photo']==photo and changed[0]['nativeWeatherSite']==legacy[0]['nativeWeatherSite']
    with p.expect_download() as download:p.locator('#backup').click()
    assert json.loads(download.value.path().read_text())==dict(version=1,plants=changed)
    p.locator('#restore').set_input_files(dict(name='v06.json',mimeType='application/json',buffer=json.dumps(dict(version=1,plants=legacy)).encode()))
    expect(p.locator('#restore-apply')).to_be_disabled()
    with p.expect_download():p.locator('#restore-backup-now').click()
    p.locator('#restore-verified').check()
    p.locator('#restore-apply').click()
    expect(p.locator('#save-status')).to_contain_text('4 株を復元')
    assert json.loads(keys()['rootlog-v1'])==legacy
    p.locator('#add').click()
    p.get_by_label('植物名',exact=True).fill('パキプス 2号')
    p.get_by_role('button',name='保存',exact=True).click()
    expect(p.locator('#wx-site')).to_have_text('トゥリアラ、マダガスカル')
    expect(p.locator('#wx-result')).to_be_visible()
    p.locator('#wx-close').click()
    card('パキプス 2号').click()
    p.locator('.plant-detail summary').click()
    p.get_by_role('button',name='この植物を削除',exact=True).click()
    expect(card('パキプス 2号')).to_have_count(0)
    assert json.loads(keys()['rootlog-v1'])==legacy
    p.locator('#nav-weather').click()
    expect(p.locator('#weather-picker')).to_be_visible()
    p.locator('#weather-plant').select_option('0')
    p.locator('#weather-open').click()
    expect(p.locator('#wx-result')).to_be_visible()
    p.locator('#wx-close').click()
    p.locator('#weather-cancel').click()
    c.set_offline(True)
    p.reload()
    expect(p.locator('.version')).to_have_text('v0.7')
    expect(p.locator('.plant-card')).to_have_count(4)
    assert json.loads(keys()['rootlog-v1'])==legacy and not errors,errors
    print('PASS: v0.6 update byte-for-byte, saved sort and photos, width 320–768, list search/sort, records and restore, known habitat auto registration, forecast charts and missing values, offline PWA')
    browser.close();server.shutdown()
