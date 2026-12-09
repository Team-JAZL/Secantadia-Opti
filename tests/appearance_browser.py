# Appearance regression checks using the shared Chromium smoke-test driver.
import json
import time
from urllib.request import urlopen

from websockets.sync.client import connect
from browser_smoke import BASE_URL, Browser, check_static_assets


# Wait for workspace.
def wait_for_workspace(browser):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if browser.js("!!document.querySelector('.app-header__appearance') && !!document.documentElement.dataset.mode"):
                browser.settle()
                return
        except AssertionError:
            pass
        time.sleep(.05)
    raise AssertionError("Workspace did not become ready")


# Reload workspace.
def reload_workspace(browser):
    browser.call("Page.reload")
    time.sleep(.15)
    wait_for_workspace(browser)


# Check preferences service.
def check_preferences_service(browser):
    result = browser.js("""(async () => {
      const {createAppearanceService} = await import('/static/appearance/appearance-service.js');
      const {APPEARANCE_STORAGE_KEY} = await import('/static/appearance/appearance-config.js');
      const events = new EventTarget(); let writes=0, removed=0, changes=0;
      const storage = {getItem:()=>'{bad json',setItem:()=>writes++,removeItem:()=>removed++};
      const service = createAppearanceService({storage,eventTarget:events,root:null,matchMedia:()=>({matches:true})});
      const defaults = service.getPreferences();
      const unsubscribe = service.subscribe(()=>changes++);
      service.updatePreferences({element:'water',mode:'light',density:'compact',panelPosition:'right'});
      const snapshot=service.getPreferences();
      service.updatePreferences({element:'invalid',mode:'invalid',density:'invalid',panelPosition:'invalid',unexpected:'bad'});
      const valid = JSON.stringify(snapshot)===JSON.stringify(service.getPreferences());
      const immutable = Object.isFrozen(snapshot) && snapshot!==service.getPreferences() && !('unexpected' in snapshot);
      const external = {...snapshot,element:'air'};
      events.dispatchEvent(new StorageEvent('storage',{key:APPEARANCE_STORAGE_KEY,newValue:JSON.stringify(external)}));
      const synced = service.getPreferences().element==='air' && writes===1;
      events.dispatchEvent(new StorageEvent('storage',{key:'unrelated',newValue:null}));
      const ignored = service.getPreferences().element==='air';
      unsubscribe(); service.resetPreferences();
      const reset = removed===1 && changes===2 && service.getPreferences().element==='air' && service.getPreferences().mode==='dark';
      service.destroy();
      events.dispatchEvent(new StorageEvent('storage',{key:APPEARANCE_STORAGE_KEY,newValue:JSON.stringify(external)}));
      const cleanup = service.getPreferences().element==='air';
      const denied = createAppearanceService({storage:{getItem(){throw Error()},setItem(){throw Error()},removeItem(){throw Error()}},root:null,eventTarget:null,matchMedia:()=>({matches:false})});
      denied.updatePreferences({element:'earth',mode:'dark'});
      const inMemory = denied.getPreferences().element==='earth'; denied.resetPreferences(); denied.destroy();
      const unknownVersion = createAppearanceService({storage:{getItem:()=>JSON.stringify({version:42,element:'water',mode:'light'})},root:null,eventTarget:null,matchMedia:()=>({matches:true})});
      const version = unknownVersion.getPreferences().element==='air' && unknownVersion.getPreferences().mode==='dark'; unknownVersion.destroy();
      return {defaults:defaults.mode==='dark' && defaults.element==='air',valid,immutable,synced,ignored,reset,cleanup,inMemory,version};
    })()""")
    assert all(result.values()), result
    print("PASS: Preference validation, immutable snapshots, corrupt/versioned data, denied storage, reset, unsubscribe and cleanup")


# Check presets and contrast.
def check_presets_and_contrast(browser):
    b = browser
    b.viewport(1100, 850)
    b.settle()
    b.js("document.querySelector('.app-header__appearance').click()")
    assert b.js("document.querySelector('.appearance-settings').open && document.activeElement.matches('.brilyante[aria-pressed=true]')")
    assert b.js("document.querySelectorAll('.brilyante[data-stone]').length===4")
    reports = []
    for mode in ["light", "dark"]:
        for element in ["air", "water", "earth", "fire"]:
            b.js(f"document.querySelector('.brilyante[data-stone={element}]').click(); document.querySelector('[data-preference=mode][data-value={mode}]').click()")
            b.settle()
            assert b.js("document.querySelector('.appearance-settings').open"), (element, mode)
            result = b.js("""(() => {
              const style=getComputedStyle(document.documentElement);
              const token=name=>style.getPropertyValue('--color-'+name).trim();
              const luminance=hex=>{const channels=hex.slice(1).match(/.{2}/g).slice(0,3).map(n=>parseInt(n,16)/255).map(n=>n<=.04045?n/12.92:((n+.055)/1.055)**2.4);return channels[0]*.2126+channels[1]*.7152+channels[2]*.0722;};
              const contrast=(a,b)=>{const [x,y]=[luminance(a),luminance(b)].sort((a,b)=>b-a);return (x+.05)/(y+.05);};
              const failures=[]; let minimumText=Infinity;
              for(const foreground of ['text','text-muted','accent']) for(const background of ['background','surface','surface-raised','accent-soft']) {
                const ratio=contrast(token(foreground),token(background));minimumText=Math.min(minimumText,ratio);
                if(ratio<4.5) failures.push({foreground,background,ratio});
              }
              for(const foreground of ['success','warning','error']) {
                const ratio=contrast(token(foreground),token('surface-raised'));minimumText=Math.min(minimumText,ratio);
                if(ratio<4.5) failures.push({foreground,ratio});
              }
              const button=contrast(token('on-accent'),token('accent'));minimumText=Math.min(minimumText,button);
              if(button<4.5) failures.push({foreground:'on-accent',ratio:button});
              for(const foreground of ['axis','function-curve','root-marker','initial-marker','second-initial-marker','approximate-root-marker','last-estimate-marker']) if(contrast(token(foreground),token('background'))<3) failures.push({foreground});
              for(const foreground of ['border','focus-ring']) for(const background of ['surface','surface-raised']) if(contrast(token(foreground),token(background))<3) failures.push({foreground,background});
              return {failures,minimumText,background:token('background'),scheme:style.colorScheme,element:document.documentElement.dataset.element,mode:document.documentElement.dataset.mode,selected:document.querySelectorAll('.brilyante[aria-pressed=true]').length};
            })()""")
            assert not result["failures"], (element, mode, result)
            assert result["background"] == ("#ffffff" if mode == "light" else "#000000"), result
            assert result["selected"] == 1 and result["element"] == element and result["mode"] == mode, result
            assert result["scheme"] == mode, result
            reports.append({"preset": f"{element}-{mode}", "minimum_text_contrast": round(result["minimumText"], 2)})
    assert b.js("document.querySelector('.appearance-settings').open"), b.js("({open:document.querySelector('.appearance-settings').open,active:document.activeElement.outerHTML})")
    b.screenshot("appearance-settings-dark.png")
    b.call("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9, "nativeVirtualKeyCode": 9})
    b.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9})
    assert b.js("document.querySelector('.appearance-settings').contains(document.activeElement)"), b.js("({open:document.querySelector('.appearance-settings').open,active:document.activeElement.outerHTML})")
    b.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    b.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    b.settle()
    assert b.js("!document.querySelector('.appearance-settings').open && document.activeElement.matches('.app-header__appearance') && document.activeElement.getAttribute('aria-expanded')==='false'"), b.js("({open:document.querySelector('.appearance-settings').open,active:document.activeElement.outerHTML,expanded:document.querySelector('.app-header__appearance').getAttribute('aria-expanded')})")
    print("PASS: Four Brilyantes and independent Light/Dark modes, palette selection, native color-scheme and modal keyboard focus")
    print("Text contrast:", json.dumps(reports))


# Check layout and preservation.
def check_layout_and_preservation(browser):
    result = browser.js("""(async () => {
      const {mountWorkspace} = await import('/static/features/workspace/workspace.js');
      const {createAppearanceService} = await import('/static/appearance/appearance-service.js');
      const host=document.createElement('div');host.style.cssText='position:fixed;inset:0;z-index:10';document.body.append(host);
      const appearance=createAppearanceService({storage:null,eventTarget:null});
      let solverCalls=0,sampleCalls=0;
      const fixture={root:1.5,functionValue:0,iterations:2,converged:true,stoppingReason:'Fixture tolerance reached',columns:[{key:'n',label:'Iteration'},{key:'x',label:'Estimate'}],rows:[{n:1,x:2},{n:2,x:1.5}]};
      const api={capabilities:{solver:true,sampling:true},solve:async()=>{solverCalls++;return fixture},sample:async()=>{sampleCalls++;return {series:[{points:[{x:-1,y:1},null,{x:1,y:1}]}],markers:[{x:1.5,y:0,label:'root'}]}}};
      const cleanup=mountWorkspace(host,{api,appearance});
      const editor=host.querySelector('.function-editor__input'),canvas=host.querySelector('canvas'),summary=host.querySelector('.result-summary'),select=host.querySelector('select');
      editor.setValue('x^2-2');editor.focus();editor.selection={ranges:[[1,3]],direction:'forward'};
      await new Promise(resolve=>setTimeout(resolve,380));
      host.querySelectorAll('.navigation-rail__item')[1].click();host.querySelector('.solver-controls__calculate').click();
      await new Promise(resolve=>setTimeout(resolve,20));
      await new Promise(resolve=>setTimeout(resolve,500));
      const baselineCalls=sampleCalls;
      const {decodeLatex}=await import('/static/components/function-editor/expression-codec.js');
      const failures=[];const views=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      for(const mode of ['light','dark']) for(const element of ['air','water','earth','fire']) for(const panelPosition of ['left','right']) for(const density of ['comfortable','compact']) {
        appearance.updatePreferences({element,mode,panelPosition,density});await views();
        const workspace=host.querySelector('.workspace'),panel=host.querySelector('.workspace__panel').getBoundingClientRect(),nav=host.querySelector('.workspace__navigation').getBoundingClientRect(),graph=canvas.getBoundingClientRect();
        const navInside=nav.left>=panel.left&&nav.right<=panel.right&&host.querySelector('.workspace__panel').contains(host.querySelector('.workspace__navigation'));
        const correctSide=panelPosition==='left'?panel.right<=graph.left+1:graph.right<=panel.left+1;
        if(!navInside||!correctSide||workspace.dataset.density!==density)failures.push({element,mode,panelPosition,density});
        if(host.querySelector('.function-editor__input')!==editor||host.querySelector('canvas')!==canvas||host.querySelector('.result-summary')!==summary||host.querySelector('select')!==select)failures.push('Rebuilt a component');
        const selection=editor.selection.ranges[0]||[];
        if(decodeLatex(editor.getValue('latex')).expression!=='x^(2)-2'||selection[0]!==1||selection[1]!==3||summary.dataset.status!=='success'||!summary.textContent.includes('1.5')||host.querySelectorAll('.iteration-table tbody tr').length!==2||host.querySelector('[data-panel=solver]').hidden)failures.push('Lost calculator state');
      }
      await new Promise(resolve=>setTimeout(resolve,300));
      const noRequests=solverCalls===1&&sampleCalls===baselineCalls;
      const beforeCompact=canvas.getBoundingClientRect().height;
      appearance.updatePreferences({density:'comfortable'});await views();
      const densityResizes=canvas.getBoundingClientRect().height<beforeCompact;
      cleanup();appearance.destroy();host.remove();
      return {failures,noRequests,solverCalls,sampleCalls,baselineCalls,densityResizes,removed:!canvas.isConnected};
    })()""")
    assert not result["failures"] and result["noRequests"] and result["densityResizes"] and result["removed"], result
    print("PASS: All 32 theme/position/density combinations preserve MathLive, selection, active panel and results; no solver/sampling reruns")


# Check canvas redraw.
def check_canvas_redraw(browser):
    result = browser.js("""(async () => {
      const {createFunctionGraph} = await import('/static/components/function-graph/function-graph.js');
      const {createAppearanceService} = await import('/static/appearance/appearance-service.js');
      const appearance=createAppearanceService({storage:null,eventTarget:null});
      let viewEvents=0;
      const graph=createFunctionGraph({onViewportChange:()=>viewEvents++});
      graph.element.style.cssText='position:fixed;inset:0;width:400px;height:300px;z-index:10';document.body.append(graph.element);
      const settle=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      await settle();
      graph.setSeries([{points:[{x:-2,y:1},{x:2,y:1}]}]);graph.setMarkers([{x:2,y:2,label:'root'}]);await settle();
      const viewport=JSON.stringify(graph.getViewport()),events=viewEvents,failures=[];
      const ctx=graph.element.querySelector('canvas').getContext('2d');
      const rgb=hex=>hex.slice(1).match(/.{2}/g).map(value=>parseInt(value,16));
      for(const mode of ['light','dark'])for(const element of ['fire','water','air','earth']) {
        appearance.updatePreferences({element,mode});graph.refreshAppearance();await settle();
        const style=getComputedStyle(graph.element),pixel=ctx.getImageData(180,100,1,1).data,expected=rgb(style.getPropertyValue('--color-function-curve').trim());
        if(!expected.every((channel,index)=>Math.abs(channel-pixel[index])<4))failures.push({element,mode,pixel:[...pixel],expected});
        const marker=ctx.getImageData(300,50,1,1).data,markerColor=rgb(style.getPropertyValue('--color-root-marker').trim());
        if(!markerColor.every((channel,index)=>Math.abs(channel-marker[index])<4))failures.push({element,mode,marker:[...marker],markerColor});
        if(JSON.stringify(graph.getViewport())!==viewport||viewEvents!==events)failures.push('Viewport changed during visual redraw');
      }
      graph.destroy();appearance.destroy();return {failures};
    })()""")
    assert not result["failures"], result
    print("PASS: Canvas background/curve/marker themes redraw in every palette while retaining viewport and data")


# Check persistence and tabs.
def check_persistence_and_tabs(browser):
    b = browser
    b.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": "dark"}]})
    b.js("localStorage.setItem('secantadia.appearance.v1','{broken'); localStorage.setItem('secantadia.test.unrelated','keep')")
    reload_workspace(b)
    assert b.js("document.documentElement.dataset.element==='air' && document.documentElement.dataset.mode==='dark'")
    b.js("document.querySelector('.app-header__appearance').click(); document.querySelector('.brilyante[data-stone=water]').click(); document.querySelector('[data-preference=mode][data-value=light]').click(); document.querySelector('[data-preference=panelPosition][data-value=right]').click(); document.querySelector('[data-preference=density][data-value=compact]').click()")
    reload_workspace(b)
    assert b.js("document.documentElement.dataset.element==='water' && document.documentElement.dataset.mode==='light' && document.querySelector('.workspace').dataset.panelPosition==='right' && document.querySelector('.workspace').dataset.density==='compact'")

    target = b.call("Target.createTarget", {"url": BASE_URL})["targetId"]
    try:
        port = b.socket.remote_address[1]
        with urlopen(f"http://127.0.0.1:{port}/json/list") as response:
            page = next(page for page in json.load(response) if page["id"] == target)
        with connect(page["webSocketDebuggerUrl"], max_size=20_000_000) as socket:
            peer = Browser.__new__(Browser)
            peer.socket, peer.counter, peer.errors = socket, 0, []
            peer.call("Runtime.enable")
            wait_for_workspace(peer)
            peer.js("document.querySelector('.app-header__appearance').click(); document.querySelector('.brilyante[data-stone=earth]').click(); document.querySelector('[data-preference=mode][data-value=dark]').click(); document.querySelector('[data-preference=panelPosition][data-value=left]').click()")
            b.settle()
            b.wait_for("document.documentElement.dataset.element==='earth' && document.documentElement.dataset.mode==='dark' && document.querySelector('.workspace').dataset.panelPosition==='left'")
            b.js("document.querySelector('.app-header__appearance').click(); document.querySelector('.appearance-settings__reset').click()")
            assert b.js("localStorage.getItem('secantadia.appearance.v1')===null && localStorage.getItem('secantadia.test.unrelated')==='keep'")
            peer.settle()
            peer.wait_for("document.documentElement.dataset.element==='air' && document.querySelector('.workspace').dataset.density==='comfortable'")
            assert not peer.errors, peer.errors
    finally:
        b.call("Target.closeTarget", {"targetId": target})
    print("PASS: Malformed-storage startup, system default, explicit mode/layout reload, actual cross-tab sync and namespaced reset")


# Check mobile.
def check_mobile(browser):
    b = browser
    if b.js("document.querySelector('.appearance-settings').open"):
        b.js("document.querySelector('.appearance-settings__close').click()")
    b.js("document.querySelector('.app-header__appearance').click(); document.querySelector('[data-preference=panelPosition][data-value=right]').click(); document.querySelector('[data-preference=density][data-value=compact]').click()")
    for width, height in [(390, 844), (320, 568)]:
        b.viewport(width, height)
        b.settle()
        assert b.js("document.documentElement.scrollWidth===innerWidth")
        assert b.js("document.querySelector('.appearance-settings').getBoundingClientRect().width<=innerWidth && document.querySelector('.appearance-settings').getBoundingClientRect().height<=innerHeight")
        assert b.js("getComputedStyle(document.querySelector('.appearance-settings')).overflowY==='auto'")
        b.js("document.querySelector('.appearance-settings__close').click()")
        b.settle()
        assert b.js("document.querySelector('.workspace').dataset.panelPosition==='right' && document.querySelector('canvas').getBoundingClientRect().width>250")
        b.js("document.querySelector('.app-header__menu').click()")
        b.settle()
        assert b.js("document.querySelector('canvas').getBoundingClientRect().width>250")
        height_before = b.js("document.querySelector('canvas').getBoundingClientRect().height")
        b.js("document.querySelector('.app-header__keyboard').click()")
        b.settle()
        assert b.js("document.querySelector('canvas').getBoundingClientRect().height") < height_before - 150
        b.js("document.querySelector('.app-header__keyboard').click(); document.querySelector('.app-header__menu').click()")
        b.settle()
        b.js("document.querySelector('.app-header__appearance').click()")
    b.screenshot("appearance-settings-mobile.png")
    b.js("document.querySelector('.appearance-settings__close').click()")
    b.viewport(1100, 850)
    b.settle()
    assert b.js("document.querySelector('canvas').getBoundingClientRect().right<=document.querySelector('.workspace__panel').getBoundingClientRect().left+1"), b.js("({position:document.querySelector('.workspace').dataset.panelPosition,collapsed:document.querySelector('.workspace').classList.contains('workspace--panel-collapsed'),canvas:document.querySelector('canvas').getBoundingClientRect().toJSON(),panel:document.querySelector('.workspace__panel').getBoundingClientRect().toJSON()})")
    b.screenshot("appearance-workspace-dark-right.png")
    print("PASS: Mobile dialog containment, 390px/320px layout, keyboard space and saved desktop panel position")


if __name__ == "__main__":
    check_static_assets()
    with Browser() as browser:
        check_preferences_service(browser)
        check_presets_and_contrast(browser)
        check_layout_and_preservation(browser)
        check_canvas_redraw(browser)
        check_persistence_and_tabs(browser)
        check_mobile(browser)
        browser.settle()
        assert not browser.errors, browser.errors
        print("PASS: No browser exceptions or failed assets")
