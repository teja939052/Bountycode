"""Chromium DOM tests: actual runtime source and Python Catalog over an embedded service bridge.
No HTTP navigation; loopback hosting is unverified in this environment.
"""
from pathlib import Path
import sys,os,re,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend/app/services/learning_studio'))
from discovery_g import Catalog
CAT=Catalog.load(ROOT/'backend/app/data/intake/experience_v1/mega_g')
USER='browser-test';SESSIONS={}
DIR=ROOT/'frontend/src/components/bc2/mega_g'
def bridge(method,arg=None,body=None):
 if method=='list':return CAT.list(preview=True)
 if method=='start':
  s=CAT.start(arg,USER,preview=True);SESSIONS[s.id]=s;return CAT.view(s,USER)
 s=SESSIONS[arg]
 if method=='act':s=CAT.apply(s,USER,**body);SESSIONS[s.id]=s
 return CAT.view(s,USER)
def load(page):
 page.expose_function('testService',bridge)
 page.set_content('<html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>'+ (DIR/'studio.css').read_text()+'</style></head><body class="bcg-host"><div id="studio"></div></body></html>')
 # Inline the same ES modules without their import/export declarations for the no-network harness.
 source=(DIR/'discovery.mjs').read_text().replace('export ','')+'\n'+re.sub(r'^import .*?;\n','',(DIR/'studio.mjs').read_text(),count=1).replace('export ','')
 page.add_script_tag(content=source+"\nmountStudio(document.getElementById('studio'),{list:()=>testService('list'),start:id=>testService('start',id),view:id=>testService('view',id),act:(id,a)=>testService('act',id,a)},{preview:true});")
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'],headless=True)
 page=browser.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce');errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 load(page);page.get_by_role('heading',name='Find without scanning').wait_for();assert page.locator('.bcg-mission').count()==28
 page.get_by_role('button',name='Enter the hands-on lab').click();page.get_by_role('button',name='Probe 39',exact=True).click();assert 'Candidates 6' in page.locator('.bcg-board-row').last.inner_text();page.get_by_role('button',name='Probe 67',exact=True).click();page.get_by_role('button',name='Probe 73',exact=True).click();assert 'Found in 3 comparisons' in page.locator('.bcg-observation').inner_text();print('PASS desktop binary search live-state decision path')
 page.get_by_role('button',name='Reset experiment').click();page.get_by_role('button',name='Probe 39',exact=True).click();page.screenshot(path=str(ROOT/'reports/desktop-lab.png'),full_page=True)
 page.get_by_role('button',name='Continue when ready').click();page.get_by_role('button',name='3',exact=True).click();page.get_by_text('Probing the first value can leave six candidates.',exact=True).wait_for();page.get_by_role('button',name='I need a hint').click();page.get_by_text('Compare how many values remain on either side.',exact=True).wait_for();page.screenshot(path=str(ROOT/'reports/desktop-feedback.png'),full_page=True)
 page.get_by_role('button',name='18',exact=True).click();page.get_by_role('button',name='Continue',exact=True).click();page.get_by_role('button',name='24 31 39',exact=True).click();page.get_by_role('button',name='Continue',exact=True).click();page.get_by_role('button',name='Save index 2 and search left',exact=True).click();page.get_by_role('button',name='Continue',exact=True).click();page.get_by_role('button',name='2',exact=True).click();page.get_by_role('button',name='Finish reflection').click();page.get_by_role('heading',name='You explored, contrasted and transferred.').wait_for();assert page.locator('.bcg-stat strong').all_inner_texts()==['4','3','1'];print('PASS desktop guided repair, sequential hint, four-stage completion and reflection')
 page.get_by_role('button',name='Today',exact=True).click();page.get_by_text('No live student plan is connected.',exact=False).wait_for();print('PASS canonical-plan empty state; no invented personalization')
 mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,device_scale_factor=1,has_touch=True,reduced_motion='reduce');mobile.on('pageerror',lambda e:errors.append(str(e)));load(mobile);mobile.get_by_role('heading',name='Find without scanning').wait_for();mobile.get_by_role('searchbox').fill('lost update');mobile.get_by_role('button',name='Expose a lost update',exact=False).click();mobile.get_by_role('button',name='Enter the hands-on lab').click();mobile.get_by_role('button',name='A: read',exact=True).click();mobile.get_by_role('button',name='B: read',exact=True).click();mobile.get_by_role('button',name='A: write',exact=True).click();mobile.get_by_role('button',name='B: write',exact=True).click();assert 'Lost update!' in mobile.locator('.bcg-observation').inner_text();assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth');mobile.screenshot(path=str(ROOT/'reports/mobile-lab.png'),full_page=True);print('PASS mobile mission search, race simulation, no horizontal overflow')
 assert not errors,errors
 print('PASS no browser JS exceptions; embedded service bridge (HTTP path not tested)')
 browser.close()
