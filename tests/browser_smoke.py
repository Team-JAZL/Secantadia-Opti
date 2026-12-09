# Real Chromium smoke checks; no frontend build tools or solver required.
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from urllib.request import urlopen

from websockets.sync.client import connect


ROOT = Path(__file__).resolve().parents[1]
BASE_URL = os.environ.get("SECANTADIA_TEST_URL", "http://127.0.0.1:5000")
ARTIFACTS = Path(os.environ.get("SECANTADIA_TEST_ARTIFACTS", str(ROOT / ".artifacts")))


# Check static assets.
def check_static_assets():
    with urlopen(BASE_URL) as response:
        assert response.status == 200
        page = response.read().decode()
    assert 'type="module"' in page and 'id="app"' in page
    static = ROOT / "app/static"
    files = [*static.rglob("*.js"), *static.rglob("*.css")]
    for file in files:
        for reference in re.findall(r'(?:from|import)\s*[\'"]([^\'"]+)[\'"]', file.read_text(encoding="utf-8")):
            if reference.startswith("."):
                assert (file.parent / reference).is_file(), (file, reference)
        with urlopen(f"{BASE_URL}/static/{file.relative_to(static).as_posix()}") as response:
            assert response.status == 200, file
    print(f"PASS: Flask page and {len(files)} stylesheet/module assets")


# Read the canonical expression from the MathLive editor.
def read_expression(browser):
    return browser.js("""import('/static/components/function-editor/expression-codec.js')
      .then(({decodeLatex}) => decodeLatex(document.querySelector('.function-editor__input').getValue('latex')).expression)""")


# Browser binary.
def browser_binary():
    candidates = [os.environ.get("BROWSER_BINARY"), shutil.which("chromium"), shutil.which("google-chrome"), shutil.which("msedge"), r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    return next((path for path in candidates if path and Path(path).is_file()), None)


class Browser:
    # Start an isolated browser session and wait for the workspace.
    def __enter__(self):
        binary = browser_binary()
        if not binary:
            raise RuntimeError("Set BROWSER_BINARY to a Chromium, Chrome, or Edge executable.")
        self.profile = tempfile.TemporaryDirectory(prefix="secantadia-browser-", ignore_cleanup_errors=True)
        args = [binary, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-breakpad", "--remote-debugging-port=0", f"--user-data-dir={self.profile.name}", "about:blank"]
        if os.environ.get("SECANTADIA_BROWSER_NO_SANDBOX") == "1":
            args.append("--no-sandbox")
        self.process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            port_file = Path(self.profile.name) / "DevToolsActivePort"
            deadline = time.monotonic() + 20
            while True:
                try:
                    port = port_file.read_text().splitlines()[0]
                    if port.isdigit():
                        break
                except (OSError, IndexError):
                    pass
                if time.monotonic() > deadline:
                    raise RuntimeError("Chromium did not expose a debugging port.")
                time.sleep(.05)
            with urlopen(f"http://127.0.0.1:{port}/json/list") as response:
                targets = json.load(response)
            target = next(target for target in targets if target["type"] == "page")
            self.socket = connect(target["webSocketDebuggerUrl"], max_size=20_000_000)
            self.counter = 0
            self.errors = []
            self.call("Runtime.enable")
            self.call("Network.enable")
            self.call("Page.enable")
            self.viewport(958, 911)
            self.call("Page.navigate", {"url": BASE_URL})
            deadline = time.monotonic() + 15
            while not self.js("document.querySelectorAll('.math-keyboard__key').length === 36 && !!document.querySelector('.function-graph__canvas')"):
                if time.monotonic() > deadline:
                    raise AssertionError(f"Workspace failed to mount: {self.errors}")
                time.sleep(.05)
            self.settle()
            return self
        except BaseException:
            self.close()
            raise

    # Dispatch a debugging protocol request and collect browser errors.
    def call(self, method, params=None):
        self.counter += 1
        request_id = self.counter
        self.socket.send(json.dumps({"id": request_id, "method": method, "params": params or {}}))
        while True:
            message = json.loads(self.socket.recv(timeout=20))
            if message.get("method") == "Runtime.exceptionThrown":
                self.errors.append(message["params"]["exceptionDetails"])
            if message.get("method") == "Network.responseReceived":
                response = message["params"]["response"]
                if response["status"] >= 400 and not (response["status"] == 400 and "/api/" in response["url"]):
                    self.errors.append(response)
            if message.get("method") == "Network.loadingFailed" and not message["params"].get("canceled"):
                self.errors.append(message["params"])
            if message.get("id") == request_id:
                if "error" in message:
                    raise AssertionError(message["error"])
                return message.get("result", {})

    # Evaluate a browser expression and return its result.
    def js(self, expression):
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in result:
            raise AssertionError(result["exceptionDetails"])
        return result["result"].get("value")

    # Settle.
    def settle(self):
        self.call("Page.bringToFront")
        self.js("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")

    # Wait for.
    def wait_for(self, expression, timeout=10):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.js(expression):
                return
            time.sleep(.03)
        raise AssertionError(f"Timed out: {expression}")

    # Viewport.
    def viewport(self, width, height):
        self.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})

    # Screenshot.
    def screenshot(self, name):
        ARTIFACTS.mkdir(exist_ok=True)
        result = self.call("Page.captureScreenshot", {"format": "png"})
        (ARTIFACTS / name).write_bytes(base64.b64decode(result["data"]))

    # Close.
    def close(self):
        if hasattr(self, "socket"):
            try:
                self.call("Browser.close")
            except Exception:
                pass
            self.socket.close()
        if hasattr(self, "process"):
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        if hasattr(self, "profile"):
            self.profile.cleanup()

    # Release the browser session after the check.
    def __exit__(self, *_):
        self.close()


# Check workspace.
def check_workspace(browser):
    b = browser
    assert b.js("document.querySelector('.app-header__brand').textContent.includes('Secantadia')")
    assert b.js("document.querySelector('.function-graph__status').textContent.includes('Enter a function')")
    assert b.js("document.documentElement.scrollWidth === innerWidth")
    assert b.js("document.querySelector('.workspace').classList.contains('workspace--keyboard-closed')")

    b.settle()
    b.js("""(() => {
      const input=document.querySelector('.function-editor__input');
      const rect=input.getBoundingClientRect();
      const x=rect.left+rect.width/2, y=rect.top+rect.height/2;
      input.focus();
      window.__mathfieldClick={x,y};
    })()""")
    b.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": b.js("__mathfieldClick.x"), "y": b.js("__mathfieldClick.y"), "button": "left", "clickCount": 1})
    b.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": b.js("__mathfieldClick.x"), "y": b.js("__mathfieldClick.y"), "button": "left", "clickCount": 1})
    b.call("Input.insertText", {"text": "x^3 - 2*x - 5"})
    actual = read_expression(b)
    assert actual == "x^(3)-2*x-5", actual
    b.js("(() => { const input=document.querySelector('.function-editor__input'); input.setValue('x-2*x-5'); input.selection={ranges:[[0,1]],direction:'forward'} })()")
    b.call("Input.insertText", {"text": "sin(x)"})
    assert read_expression(b) == "sin(x)-2*x-5"
    b.js("document.querySelector('.app-header__keyboard').click(); document.querySelector('[data-action=backspace]').click()")
    assert b.js("document.querySelector('.function-editor').dataset.status==='incomplete'")
    b.js("(() => { const input=document.querySelector('.function-editor__input'); input.setValue('x-2*x-5'); input.selection={ranges:[[1,1]],direction:'none'}; document.querySelector('[data-text=\"7\"]').click() })()")
    actual = read_expression(b)
    assert actual == "x*7-2*x-5", actual
    print("PASS: Physical MathLive input, selection replacement, on-screen backspace and cursor insertion")
    b.screenshot("desktop.png")

    b.js("document.querySelectorAll('.navigation-rail__item')[1].click(); const x1 = document.querySelector('.solver-controls__field--x1 input'); x1.value = '4.5'; x1.dispatchEvent(new Event('input', {bubbles:true})); const select = document.querySelector('.solver-controls__select'); select.value = 'newton'; select.dispatchEvent(new Event('change'))")
    assert b.js("document.querySelector('.solver-controls__field--x1').hidden && document.querySelector('.solver-controls__field--x1 input').disabled")
    b.js("document.querySelectorAll('.navigation-rail__item')[2].click(); document.querySelectorAll('.navigation-rail__item')[0].click()")
    assert read_expression(b) == "x*7-2*x-5"
    b.js("document.querySelectorAll('.navigation-rail__item')[1].click(); const method = document.querySelector('.solver-controls__select'); method.value = 'secant'; method.dispatchEvent(new Event('change'))")
    assert b.js("document.querySelector('.solver-controls__field--x1 input').value === '4.5'")
    print("PASS: Panel navigation, method-specific fields and retained initial guesses")

    for field, value in [("x0", ""), ("x0", "Infinity"), ("x1", "NaN"), ("tolerance", "0"), ("tolerance", "-1"), ("tolerance", "Infinity")]:
        b.js(f"(() => {{ const field = document.querySelector('.solver-controls__field--{field} input'); field.value={json.dumps(value)}; field.dispatchEvent(new Event('input', {{bubbles:true}})); document.querySelector('.solver-controls__calculate').click(); }})()")
        assert b.js(f"document.querySelector('.solver-controls__field--{field} input').getAttribute('aria-invalid') === 'true'"), (field, value)
        b.js("document.querySelector('.solver-controls__reset').click(); document.querySelectorAll('.navigation-rail__item')[0].click(); document.querySelector('.function-editor__examples button').click(); document.querySelectorAll('.navigation-rail__item')[1].click()")
    b.js("document.querySelector('.solver-controls__calculate').click()")
    b.wait_for("document.querySelector('.result-summary').dataset.status === 'success'")
    assert b.js("document.querySelector('.result-summary').textContent.includes('Converged')")
    b.js("document.querySelector('.solver-controls__reset').click(); document.querySelector('.solver-controls__calculate').click()")
    assert b.js("document.querySelector('.function-editor__input').getAttribute('aria-invalid') === 'true' && !document.querySelector('[data-panel=function]').hidden")
    print("PASS: Numeric validation, empty-expression validation, reset and real backend calculation")

    b.js("(() => { const canvas=document.querySelector('canvas'); window.graphBefore=canvas.toDataURL(); window.graphBeforePixels=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data; document.querySelector('[data-action=in]').click(); })()")
    b.settle()
    assert b.js("graphBefore !== document.querySelector('canvas').toDataURL()")
    b.js("window.graphZoomed = document.querySelector('canvas').toDataURL(); document.querySelector('[data-action=out]').click()")
    b.settle()
    assert b.js("graphZoomed !== document.querySelector('canvas').toDataURL()")
    b.js("document.querySelector('[data-action=out]').click()")
    b.settle()
    assert b.js("graphBefore !== document.querySelector('canvas').toDataURL()")
    b.js("document.querySelector('[data-action=reset]').click()")
    b.settle()
    reset_difference = b.js("""(() => {
      const canvas=document.querySelector('canvas'), pixels=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
      let changed=0;
      for(let i=0;i<pixels.length;i+=4) if(pixels[i]!==graphBeforePixels[i]||pixels[i+1]!==graphBeforePixels[i+1]||pixels[i+2]!==graphBeforePixels[i+2]) changed++;
      return changed/(pixels.length/4);
    })()""")
    assert reset_difference < .01, reset_difference
    position = b.js("(() => { const r = document.querySelector('canvas').getBoundingClientRect(); return {x:r.x+r.width/2,y:r.y+r.height/2}; })()")
    b.call("Input.dispatchMouseEvent", {"type": "mousePressed", "button": "left", "clickCount": 1, **position})
    b.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "button": "left", "buttons": 1, "x": position["x"] + 37, "y": position["y"] + 29})
    b.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "button": "left", "clickCount": 1, "x": position["x"] + 37, "y": position["y"] + 29})
    b.settle()
    assert b.js("graphBefore !== document.querySelector('canvas').toDataURL()")
    b.js("document.querySelector('[data-action=reset]').click(); document.querySelector('canvas').focus()")
    b.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "ArrowRight", "code": "ArrowRight"})
    b.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "ArrowRight", "code": "ArrowRight"})
    b.settle()
    assert b.js("graphBefore !== document.querySelector('canvas').toDataURL()")
    b.call("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": position["x"], "y": position["y"], "deltaX": 0, "deltaY": 80})
    b.settle()
    print("PASS: Graph zoom, reset, pointer pan and physical keyboard pan")

    before = b.js("document.querySelector('canvas').getBoundingClientRect().width")
    b.js("document.querySelector('.app-header__menu').click()")
    b.settle()
    assert b.js("document.querySelector('canvas').getBoundingClientRect().width") > before + 250
    assert b.js("document.querySelector('canvas').width === Math.round(document.querySelector('canvas').getBoundingClientRect().width)")
    height = b.js("document.querySelector('canvas').getBoundingClientRect().height")
    b.js("document.querySelector('.math-keyboard__close').click()")
    b.settle()
    assert b.js("document.querySelector('canvas').getBoundingClientRect().height") > height + 200
    b.js("document.querySelector('.app-header__keyboard').click(); document.querySelector('.app-header__menu').click()")
    b.settle()
    panel_width = b.js("Number(document.querySelector('.workspace__resize').getAttribute('aria-valuenow'))")
    b.js("document.querySelector('.workspace__resize').focus()")
    b.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "ArrowRight", "code": "ArrowRight"})
    b.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "ArrowRight", "code": "ArrowRight"})
    b.settle()
    assert b.js("Number(document.querySelector('.workspace__resize').getAttribute('aria-valuenow')) === " + str(panel_width - 16))
    print("PASS: Panel/keyboard collapse, persistent toggle, graph resize and accessible panel resizing")

    b.viewport(390, 844)
    b.settle()
    assert b.js("document.documentElement.scrollWidth === innerWidth")
    assert b.js("document.querySelector('canvas').getBoundingClientRect().height >= 150")
    assert b.js("document.querySelector('canvas').getBoundingClientRect().width > 300")
    assert b.js("document.querySelector('.math-keyboard').scrollWidth > document.querySelector('.math-keyboard').clientWidth")
    b.screenshot("mobile.png")
    mobile_graph_height = b.js("document.querySelector('canvas').getBoundingClientRect().height")
    b.js("document.querySelector('.app-header__menu').click()")
    b.settle()
    assert b.js("document.querySelector('canvas').getBoundingClientRect().height > " + str(mobile_graph_height))
    b.js("document.querySelector('.app-header__keyboard').click()")
    b.settle()
    assert b.js("document.documentElement.scrollWidth === innerWidth")
    b.viewport(320, 568)
    b.settle()
    assert b.js("document.documentElement.scrollWidth === innerWidth")
    print("PASS: 390px and 320px layouts, usable mobile graph and internal keyboard scrolling")


# Check tolerance only contract.
def check_tolerance_only_contract(browser):
    result = browser.js("""(async () => {
      const {DEFAULT_METHOD, DEFAULT_PARAMETERS, METHODS, PARAMETER_FIELDS} = await import('/static/features/calculator/method-config.js');
      const {defaultInputs, createWorkspaceState} = await import('/static/features/workspace/workspace-state.js');
      const {createSampleCalculation} = await import('/static/features/calculator/sample-calculations.js');
      const {createSolverControls} = await import('/static/components/solver-controls/solver-controls.js');
      const {createApi} = await import('/static/js/api.js');
      const {createWorkspaceController} = await import('/static/features/workspace/workspace-controller.js');
      const sameKeys=(object,keys)=>JSON.stringify(Object.keys(object).sort())===JSON.stringify([...keys].sort());
      const defaults=DEFAULT_METHOD==='secant' && JSON.stringify(DEFAULT_PARAMETERS)===JSON.stringify({x0:'2',x1:'3',tolerance:'0.000001'}) && sameKeys(defaultInputs().parameters,['x0','x1','tolerance']);
      const controls=createSolverControls();
      const onlyFields=controls.element.querySelectorAll('input').length===3 && sameKeys(PARAMETER_FIELDS,['x0','x1','tolerance']);
      let fields=true,samples=true,validation=true;
      for(const method of ['secant','newton']) {
        const keys=method==='secant'?['x0','x1','tolerance']:['x0','tolerance'];
        fields &&= JSON.stringify(METHODS[method].fields)===JSON.stringify(keys);
        controls.update({method,parameters:{...DEFAULT_PARAMETERS,x1:'4.5'}});
        fields &&= controls.element.querySelectorAll('input:not(:disabled)').length===keys.length;
        fields &&= controls.element.querySelector('.solver-controls__field--x1 input').value==='4.5';
        const checked=controls.validate(method,{...DEFAULT_PARAMETERS,unexpected:'1'});
        validation &&= checked.valid && sameKeys(checked.values,keys);
        samples &&= sameKeys(createSampleCalculation(method).parameters,keys);
      }
      controls.destroy();
      const fixture={root:2,functionValue:0,iterations:0,converged:true,stoppingReason:'test',columns:[],rows:[]};
      const originalFetch=globalThis.fetch,requests=[];
      let payloads=true,rejected=true;
      globalThis.fetch=async(url,options)=>{requests.push(JSON.parse(options.body));return {ok:true,json:async()=>fixture}};
      try {
        const api=createApi({solverUrl:'/test-only/solve'});
        for(const method of ['secant','newton']) {
          const parameters={x0:2,tolerance:1e-6,...(method==='secant'?{x1:3}:{})};
          const payload={expression:'x^2-2',method,parameters};
          await api.solve(payload);
          const sent=requests.at(-1);
          payloads &&= sameKeys(sent,['expression','method','parameters']) && sent.expression===payload.expression && sent.method===method && sameKeys(sent.parameters,Object.keys(parameters)) && Object.entries(parameters).every(([key,value])=>sent.parameters[key]===value);
          for(const key of ['maxIterations','max_iterations','budget','_test_update_ceiling']) for(const nested of [false,true]) {
            const invalid=structuredClone(payload);
            (nested?invalid.parameters:invalid)[key]=1;
            const count=requests.length;
            try { await api.solve(invalid); rejected=false; }
            catch(error) { rejected &&= error.message.includes('client iteration limits') && requests.length===count; }
          }
        }
      } finally { globalThis.fetch=originalFetch; }
      const state=createWorkspaceState(),noop=()=>{};
      const component={update:noop,setActive:noop,setValue:noop,setError:noop,setErrors:noop,setConnected:noop,setData:noop,setViewport:noop,setSeries:noop,setMarkers:noop,setStatus:noop,reveal:noop};
      const controller=createWorkspaceController({state,api:{capabilities:{solver:false,sampling:false}}});
      controller.connect({header:component,navigation:component,editor:component,solver:component,graph:component,summary:component,table:component,setLayout:noop});
      controller.actions.parameterChange('budget','1');
      const ignoresUnknown=sameKeys(state.get().parameters,['x0','x1','tolerance']);
      controller.actions.parameterChange('x1','4.5');
      controller.actions.methodChange('newton');controller.actions.loadSample();
      const samplePreservesHidden=state.get().parameters.x1==='4.5' && sameKeys(state.get().parameters,['x0','x1','tolerance']);
      controller.actions.reset();
      const reset=JSON.stringify(state.get().parameters)===JSON.stringify(DEFAULT_PARAMETERS);
      controller.destroy();state.destroy();
      return {defaults,onlyFields,fields,samples,validation,payloads,rejected,ignoresUnknown,samplePreservesHidden,reset};
    })()""")
    assert all(result.values()), result
    print("PASS: Tolerance-only controls, defaults, sample/reset state, hidden guess preservation and HTTP payload rejection")


# Check sample calculations.
def check_sample_calculations(browser):
    b = browser
    b.viewport(958, 911)
    b.js("document.querySelectorAll('.navigation-rail__item')[1].click(); document.querySelector('.solver-controls__reset').click()")
    normal_panel_width = b.js("document.querySelector('.workspace__panel').getBoundingClientRect().width")
    b.js("document.querySelector('.solver-controls__sample-button').click()")
    b.settle()
    assert b.js("document.querySelector('.result-summary').dataset.status==='success' && !document.querySelector('.result-summary__notice').hidden && document.querySelector('.result-summary__notice').textContent.includes('Secant')")
    assert read_expression(b) == "x^(3)-2*x-5"
    assert b.js("document.querySelectorAll('.result-summary dd')[2].textContent==='6'")
    b.screenshot("sample-secant-summary.png")
    b.js("document.querySelectorAll('.navigation-rail__item')[2].click()")
    assert b.js("document.querySelectorAll('.iteration-table tbody tr').length===6 && document.querySelector('.iteration-table__notice').textContent.includes('Sample data')")
    b.settle()
    assert b.js("[...document.querySelectorAll('.iteration-table th')].map(cell=>cell.textContent)") == ["Iteration", "xᵢ", "xᵢ₊₁", "f(xᵢ)", "f(xᵢ₊₁)", "xᵢ₊₂", "|xᵢ₊₂ − xᵢ₊₁|", "0.000001"]
    assert b.js("[...document.querySelector('.iteration-table tbody tr').cells].slice(0,5).map(cell=>cell.textContent)") == ["0", "2", "3", "-1", "16"]
    assert b.js("document.querySelector('.iteration-table tbody tr:first-child td:last-child').textContent==='FALSE' && document.querySelector('.iteration-table tbody tr:last-child td:last-child').textContent==='TRUE'")
    assert b.js("(() => { const scroll=document.querySelector('.iteration-table__scroll'),hint=document.querySelector('.iteration-table__scroll-hint'); return !scroll.contains(document.querySelector('.iteration-table__heading') || null) && (scroll.scrollWidth>scroll.clientWidth)===!hint.hidden; })()")
    assert b.js("document.querySelector('.workspace__panel').getBoundingClientRect().width") > normal_panel_width + 100
    assert b.js("document.querySelector('.iteration-table tbody tr:last-child [data-column=error]').textContent.includes('E-10')")
    b.screenshot("sample-secant-iterations.png")
    b.js("document.querySelector('.iteration-table__scroll').scrollLeft=10000")
    b.settle()
    assert b.js("document.querySelector('.iteration-table__scroll').scrollLeft>0 && document.querySelector('.iteration-table tbody tr:last-child td:last-child').getBoundingClientRect().right<=document.querySelector('.iteration-table__scroll').getBoundingClientRect().right+1 && document.documentElement.scrollWidth===innerWidth")
    b.screenshot("sample-secant-tolerance-check.png")
    b.js("document.querySelectorAll('.navigation-rail__item')[1].click(); const sampleMethod=document.querySelector('select'); sampleMethod.value='newton'; sampleMethod.dispatchEvent(new Event('change')); document.querySelector('.solver-controls__sample-button').click()")
    assert b.js("document.querySelector('.workspace__panel').getBoundingClientRect().width") == normal_panel_width
    assert b.js("document.querySelectorAll('.result-summary dd')[2].textContent==='4' && document.querySelector('.solver-controls__field--x1').hidden")
    b.js("document.querySelectorAll('.navigation-rail__item')[2].click()")
    assert b.js("document.querySelectorAll('.iteration-table tbody tr').length===4 && document.querySelector('.iteration-table__notice').textContent.includes('Newton')")
    assert b.js("[...document.querySelectorAll('.iteration-table th')].map(cell=>cell.textContent)") == ["Iteration", "xᵢ", "f(xᵢ)", "f′(xᵢ)", "xᵢ₊₁", "|xᵢ₊₁ − xᵢ|", "0.000001"]
    assert b.js("[...document.querySelector('.iteration-table tbody tr').cells].map(cell=>cell.textContent)") == ["0", "2", "-1", "10", "2.1", "0.1", "FALSE"]
    assert b.js("document.querySelector('.iteration-table tbody tr:last-child td:last-child').textContent==='TRUE'")
    b.settle()
    assert b.js("document.querySelector('.iteration-table__scroll').scrollLeft===0")
    assert b.js("(() => { const scroll=document.querySelector('.iteration-table__scroll'),hint=document.querySelector('.iteration-table__scroll-hint'); return !scroll.contains(document.querySelector('.iteration-table__heading') || null) && (scroll.scrollWidth>scroll.clientWidth)===!hint.hidden; })()")
    b.screenshot("sample-newton-iterations.png")
    assert b.js("(async()=>{const {createIterationColumns}=await import('/static/features/calculator/method-config.js');const columns=createIterationColumns('newton','0.0001');columns[0].label='changed';return columns.at(-1).label==='0.0001'&&columns.at(-1).title.includes('0.0001')&&createIterationColumns('newton','0.001')[0].label==='Iteration'})()")
    b.js("document.querySelectorAll('.navigation-rail__item')[1].click(); document.querySelector('.solver-controls__calculate').click()")
    b.wait_for("document.querySelector('.result-summary').dataset.status==='success'")
    assert b.js("document.querySelector('.result-summary__notice').hidden")
    b.js("document.querySelector('.solver-controls__sample-button').click(); const tolerance=document.querySelector('.solver-controls__field--tolerance input'); tolerance.value='0.001'; tolerance.dispatchEvent(new Event('input',{bubbles:true}))")
    assert b.js("document.querySelector('.result-summary').dataset.status==='stale' && document.querySelector('.result-summary__notice').hidden && document.querySelectorAll('.iteration-table tbody tr').length===0")
    b.js("document.querySelector('.solver-controls__sample-button').click(); document.querySelector('.solver-controls__reset').click()")
    assert b.js("document.querySelector('.result-summary').dataset.status==='idle' && document.querySelector('.function-editor__input').getValue('latex')==='' && document.querySelectorAll('.iteration-table tbody tr').length===0")
    print("PASS: Full-width spreadsheet tables for Secant/Newton, restored solver width, derivative values, tolerance checks, sample provenance and reset")


# Check iteration panel layout.
def check_iteration_panel_layout(browser):
    b = browser
    b.viewport(1100, 850)
    b.js("document.querySelectorAll('.navigation-rail__item')[1].click()")
    normal_width = b.js("document.querySelector('.workspace__panel').getBoundingClientRect().width")
    for method in ["secant", "newton"]:
        b.js(f"(() => {{const select=document.querySelector('select');select.value='{method}';select.dispatchEvent(new Event('change'));document.querySelector('.solver-controls__sample-button').click();document.querySelectorAll('.navigation-rail__item')[2].click();}})()")
        for position in ["left", "right"]:
            for density in ["comfortable", "compact"]:
                b.js(f"document.querySelector('.app-header__appearance').click();document.querySelector('[data-preference=panelPosition][data-value={position}]').click();document.querySelector('[data-preference=density][data-value={density}]').click();document.querySelector('.appearance-settings__close').click()")
                b.settle()
                assert b.js("(() => { const scroll=document.querySelector('.iteration-table__scroll'),hint=document.querySelector('.iteration-table__scroll-hint'); return !scroll.contains(document.querySelector('.iteration-table__heading') || null) && (scroll.scrollWidth>scroll.clientWidth)===!hint.hidden && document.documentElement.scrollWidth===innerWidth; })()"), (method, position, density)
                assert b.js("document.querySelector('.result-summary').dataset.status==='success'") and read_expression(b) == "x^(3)-2*x-5"
    width = b.js("document.querySelector('.workspace__panel').getBoundingClientRect().width")
    b.js("document.querySelector('.workspace__resize').focus()")
    b.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "ArrowLeft", "code": "ArrowLeft"})
    b.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "ArrowLeft", "code": "ArrowLeft"})
    b.settle()
    assert b.js("document.querySelector('.workspace__panel').getBoundingClientRect().width") >= width + 15
    b.js("document.querySelectorAll('.navigation-rail__item')[1].click()")
    assert b.js("document.querySelector('.workspace__panel').getBoundingClientRect().width") == normal_width
    b.js("document.querySelectorAll('.navigation-rail__item')[2].click()")
    graph_width = b.js("document.querySelector('canvas').getBoundingClientRect().width")
    b.js("document.querySelector('.app-header__menu').click()")
    b.settle()
    assert b.js("document.querySelector('canvas').getBoundingClientRect().width > " + str(graph_width + 200))
    b.js("document.querySelector('.app-header__menu').click()")
    b.viewport(390, 844)
    b.settle()
    assert b.js("document.documentElement.scrollWidth===innerWidth && document.querySelector('canvas').getBoundingClientRect().width>300")
    assert b.js("document.querySelector('.iteration-table__scroll').scrollWidth>document.querySelector('.iteration-table__scroll').clientWidth && !document.querySelector('.iteration-table__scroll-hint').hidden")
    b.screenshot("sample-iterations-mobile.png")
    print("PASS: Iterations auto-fit for both methods, panel positions and densities; independent resizing, collapse and mobile fallback")


# Check components.
def check_components(browser):
    result = browser.js("""(async () => {
      const {createFunctionEditor} = await import('/static/components/function-editor/function-editor.js');
      const {createFunctionGraph} = await import('/static/components/function-graph/function-graph.js');
      const {createWorkspaceState} = await import('/static/features/workspace/workspace-state.js');
      const {createWorkspaceController} = await import('/static/features/workspace/workspace-controller.js');
      const host = document.createElement('div'); document.body.append(host);
      const changes = [];
      const editor = createFunctionEditor({value:'2+3', onChange:value=>changes.push(value)});
      host.append(editor.element); editor.focus(); editor.moveCursor(-1); editor.insertText('x');
      const portable = editor.getValue()==='2+x*3' && changes[0].expression==='2+x*3';
      const moved = document.createElement('section'); host.append(moved); moved.append(editor.element);
      editor.backspace(); const reparented = editor.getValue()==='2+3'; editor.destroy(); host.remove();
      const graph = createFunctionGraph(); graph.element.style.cssText='position:fixed;inset:0;width:400px;height:300px;z-index:20'; document.body.append(graph.element);
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      graph.setSeries([{points:[{x:-2,y:1},{x:-1,y:1},null,{x:1,y:1},{x:2,y:1}]}]);
      graph.setMarkers([{x:0,y:0,label:'root'}]);
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      const canvas = graph.element.querySelector('canvas'), ctx=canvas.getContext('2d');
      const pixel=ctx.getImageData(200,100,1,1).data;
      const gap = !(pixel[2] > pixel[0]+40 && pixel[2] > pixel[1]+40);
      graph.destroy();
      const state = createWorkspaceState(); let resolveOld;
      const api = {capabilities:{solver:true,sampling:false},solve:()=>new Promise(resolve=>resolveOld=resolve)};
      const noop=()=>{};
      const component = {update:noop,setActive:noop,setValue:noop,setError:noop,setErrors:noop,setConnected:noop,setData:noop,setViewport:noop,setSeries:noop,setMarkers:noop,setStatus:noop};
      const controller = createWorkspaceController({state,api});
      controller.connect({header:component,navigation:component,editor:component,solver:{...component,validate:()=>({valid:true,errors:{},values:{x0:2,x1:3,tolerance:1e-6}})},graph:component,summary:component,table:component,setLayout:noop});
      controller.actions.expressionChange('x^2-2');
      const pending = controller.actions.calculate();
      controller.actions.expressionChange('x^3-2');
      resolveOld({root:1.4,functionValue:0,iterations:5,converged:true,stoppingReason:'test',columns:[],rows:[]});
      await pending;
      const protectedResult = state.get().calculation.result===null && state.get().expression==='x^(3)-2';
      controller.destroy(); state.destroy();
      return {portable,reparented,gap,protectedResult};
    })()""")
    assert all(result.values()), result
    print("PASS: Portable/reparented editor, graph data gaps, component cleanup and stale solver response guard")


if __name__ == "__main__":
    check_static_assets()
    with Browser() as browser:
        check_tolerance_only_contract(browser)
        check_workspace(browser)
        check_components(browser)
        check_sample_calculations(browser)
        check_iteration_panel_layout(browser)
        browser.settle()
        assert not browser.errors, browser.errors
        print("PASS: No browser exceptions or failed assets")
    print(f"Screenshots: {ARTIFACTS}")
