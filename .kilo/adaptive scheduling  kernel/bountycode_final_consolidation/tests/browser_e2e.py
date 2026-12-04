"""Run with Playwright on a machine where browser navigation is permitted.
Tests actual controls, responsive overflow, lesson completion and withheld review.
No production authentication, npm bundling or compiler test in this standalone suite.
"""
from pathlib import Path
import threading, re
from demo import make_server
from playwright.sync_api import sync_playwright,expect

def main():
    server=make_server(0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None,headless=True)
            page=browser.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce');errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}',wait_until='domcontentloaded',timeout=10000)
            expect(page.get_by_role('heading',name='Build your placement foundation.')).to_be_visible(timeout=10000)
            page.get_by_role('button',name='Journey',exact=True).click();page.get_by_role('searchbox',name='Search topics').fill('C++');page.get_by_label('Select subject').select_option('C++')
            page.get_by_role('searchbox',name='Search topics').fill('classes');page.get_by_role('button',name='Open learning module',exact=True).first.click();page.get_by_role('button',name='Start interactive exercise').click()
            page.get_by_role('button',name='Directly assign private count',exact=True).click();expect(page.get_by_text('The expected answer is',exact=False)).to_be_visible();page.get_by_role('button',name='Return to question').click();expect(page.get_by_text('Assisted retry',exact=False)).to_be_visible();page.get_by_role('button',name='Through a public operation',exact=True).click();page.get_by_role('button',name='All supported updates can enforce them',exact=True).click();page.get_by_role('button',name='Continue to next activity').click();expect(page.get_by_role('heading',name='Topic practice complete')).to_be_visible()
            page.get_by_role('button',name='Journey',exact=True).click();page.get_by_label('Select subject').select_option('DSA');page.get_by_role('searchbox',name='Search topics').fill('MST');page.get_by_role('button',name='Open learning module').click();page.get_by_role('button',name='Start interactive exercise').click()
            # Select exact correct options from the current test fixture (kept server-side in this test only).
            for _ in range(2):
                state=next(reversed(server.preview_store.sessions.values()))['state']['child'];index=0 if state['phase']=='predict' else 1
                page.locator('.bf-panel button').nth(state['orders'][index].index(0)).click()
            page.get_by_role('button',name='Continue to next activity').click();expect(page.get_by_role('heading',name='Experiment workspace')).to_be_visible();page.get_by_role('button',name='Next operation').click();expect(page.locator('.bc-studio svg')).to_be_visible();page.get_by_role('button',name='Undo',exact=True).click()
            page.get_by_role('button',name='Test my understanding').click();state=next(reversed(server.preview_store.sessions.values()))['state']['child'];page.locator('#answer').fill(str(state['task']['answer']));page.get_by_role('button',name='Check answer').click();page.get_by_role('button',name='Continue to next activity').click();expect(page.get_by_role('heading',name='Topic practice complete')).to_be_visible()
            page.get_by_role('button',name='Practice',exact=True).click();page.get_by_role('button',name='Start timed practice').click();expect(page.get_by_text('Question 1 of',exact=False)).to_be_visible();expect(page.get_by_text('Expected:',exact=False)).to_have_count(0);page.get_by_role('button',name='Finish assessment').click();expect(page.get_by_text('Expected:',exact=False).first).to_be_visible()
            page.set_viewport_size({'width':360,'height':800});page.get_by_role('button',name='Today',exact=True).click();assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1'),'Horizontal viewport overflow';assert not errors,errors
            print('PASS: browser navigation, scenario repair, model manipulation, topic completion, timed review, mobile overflow and console errors');browser.close()
    finally:server.shutdown();server.server_close();thread.join()
if __name__=='__main__':main()
