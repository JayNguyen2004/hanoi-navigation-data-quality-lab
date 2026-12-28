"""Optional browser integration test and screenshot capture via local Chromium/Playwright."""
from pathlib import Path
import argparse,json
from playwright.sync_api import sync_playwright

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dashboard',type=Path,default=Path('results/v3/dashboard.html'))
    p.add_argument('--capture',type=Path,default=Path('docs/media/v3-dashboard.png'))
    p.add_argument('--chromium',default='/usr/bin/chromium')
    a=p.parse_args();a.capture.parent.mkdir(parents=True,exist_ok=True);errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.chromium,headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':1500,'height':1100},device_scale_factor=1)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(a.dashboard.resolve().as_uri(),wait_until='load')
        page.locator('#result strong').wait_for()
        assert '2.209 km' in page.locator('#result strong').inner_text(),page.locator('#result').inner_text()
        assert '480 / 480' in page.locator('#metrics').inner_text()
        # All five named pairs, every UI mode: JS engine matches saved Python buffer/midday outcomes and distances.
        comparisons=0
        for mode in ['motorcar','motorcycle','foot']:
            page.select_option('#mode',mode)
            for case in ['WE-01','EW-02','NS-03','SN-04','SW-SE-05']:
                page.select_option('#preset',case)
                for alg in ['astar','dijkstra']:
                    page.select_option('#algorithm',alg)
                    actual=page.evaluate('''()=>({status:route.status,distance:route.distance??null,expected:D.named_results.find(x=>x.scope==='buffer'&&x.slot==='midday'&&x.mode===$('mode').value&&x.case===$('preset').value)})''')
                    assert actual['status']==actual['expected']['status'],actual
                    if actual['distance'] is not None:assert abs(actual['distance']-actual['expected']['distance_m'])<.002,actual
                    comparisons+=1
        # Custom map pick via actual pointer events at two known eligible coordinates.
        page.select_option('#mode','motorcar');page.select_option('#algorithm','astar');page.select_option('#preset','SW-SE-05')
        page.click('#fitBuffer');page.click('#pickStart')
        pos=page.evaluate('''()=>{let c=named.find(x=>x.id==='SW-SE-05'),p=project(currentGraph().nodes[c.start]),b=map.getBoundingClientRect();return {x:p[0]+b.left,y:p[1]+b.top}}''')
        page.mouse.click(pos['x'],pos['y'])
        page.click('#pickEnd')
        pos=page.evaluate('''()=>{let c=named.find(x=>x.id==='SW-SE-05'),p=project(currentGraph().nodes[c.end]),b=map.getBoundingClientRect();return {x:p[0]+b.left,y:p[1]+b.top}}''')
        page.mouse.click(pos['x'],pos['y']);page.click('#route')
        assert '2.209 km' in page.locator('#result strong').inner_text()
        page.click('#plus');page.click('#minus');page.click('#fitWard');page.click('#fitBuffer')
        page.select_option('#issueFilter','ward');page.select_option('#issueFilter','topology_review')
        page.uncheck('#context');page.check('#context')
        assert not errors,errors
        page.screenshot(path=str(a.capture),full_page=True)
        # Mobile viewport layout smoke check.
        page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(200)
        assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'), 'mobile horizontal overflow'
        assert not errors,errors
        print(json.dumps({'named_python_js_comparisons':comparisons,'custom_endpoint_clicks':2,'desktop_capture':str(a.capture),'mobile_no_horizontal_overflow':True,'page_errors':errors},indent=2))
        browser.close()
if __name__=='__main__':main()
