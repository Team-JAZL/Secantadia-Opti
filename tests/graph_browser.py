# Phase 06 browser checks: real plotting/solves, marker lifetime and request races.
from browser_smoke import Browser, check_static_assets


# Check real graph.
def check_real_graph(browser):
    result = browser.js("""(async () => {
      const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
      const until=async check=>{for(let i=0;i<100;i++){if(check())return;await wait(30)}throw new Error(`Timed out waiting for graph: ${document.querySelector('.result-summary')?.dataset.status}; ${document.querySelector('.function-editor')?.dataset.status}; ${document.querySelector('.workspace')?.dataset.activePanel}; ${[...document.querySelectorAll('.solver-controls__fields input')].map(e=>[e.value,e.disabled,e.getAttribute('aria-invalid')])}; ${document.querySelector('.function-editor__input')?.getValue('latex')}`)};
      const {expressionToLatex}=await import('/static/components/function-editor/expression-codec.js');
      const requests={solve:0,sample:0},original=window.fetch;
      window.fetch=(url,...args)=>{if(url==='/api/solve')requests.solve++;if(url==='/api/sample')requests.sample++;return original(url,...args)};
      const edit=(selector,value)=>{const input=document.querySelector(selector);if(input.matches('.function-editor__input')){input.setValue(expressionToLatex(value));input.dispatchEvent(new Event('input',{bubbles:true}))}else{input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}))}};
      const expression=value=>edit('.function-editor__input',value);
      const parameter=(name,value)=>edit(`.solver-controls__field--${name} input`,value);
      const labels=()=>[...document.querySelectorAll('.function-graph__legend li')].map(item=>item.textContent);
      const calculate=async()=>{document.querySelector('.solver-controls__calculate').click();await until(()=>document.querySelector('.result-summary').dataset.status==='success')};
      try {
        expression('x^2-2');parameter('x0','1');parameter('x1','2');
        await until(()=>document.querySelector('.function-graph__status').hidden);
        const curve=document.querySelector('canvas').toDataURL();
        await calculate();
        const secant=labels().length===3&&labels()[0].includes('x₀ (1, -1)')&&labels()[1].includes('x₁ (2, 2)')&&labels()[2].includes('Approximate root');
        const root=Number(document.querySelector('.result-summary dd').textContent);
        const rootMatches=labels()[2].includes(Number(root.toPrecision(7)).toString());
        const beforeView=document.querySelector('canvas').toDataURL();
        document.querySelector('[data-action=in]').click();await wait(450);
        const navigation=labels().length===3&&requests.solve===1&&beforeView!==document.querySelector('canvas').toDataURL();
        const calls={...requests};
        document.querySelector('.app-header__appearance').click();document.querySelector('.brilyante[data-stone=water]').click();document.querySelector('[data-preference=mode][data-value=dark]').click();document.querySelector('.appearance-settings__close').click();
        await wait(450);
        const appearance=labels().length===3&&requests.solve===calls.solve&&requests.sample===calls.sample;
        const sampleCount=requests.sample;
        parameter('tolerance','0.00001');await wait(350);
        const invalidated=labels().length===0&&requests.sample===sampleCount&&document.querySelector('.function-graph__status').hidden;
        await calculate();await calculate();
        const repeated=labels().length===3;
        const select=document.querySelector('.solver-controls__select');select.value='newton';select.dispatchEvent(new Event('change'));
        const methodClears=labels().length===0;
        await calculate();
        const newton=labels().length===2&&!labels().some(label=>label.startsWith('x₁'));
        expression('sqrt(x)');parameter('x0','0');await calculate();
        const exact=labels().length===2&&labels()[0].includes('(0, 0)')&&document.querySelectorAll('.iteration-table tbody tr').length===0;
        expression('exp(100*x)');parameter('tolerance','0.1');await calculate();
        const suspicious=labels().some(label=>label.includes('residual warning'))&&!labels().some(label=>label.includes('Approximate root'));
        expression('x^2+1');parameter('tolerance','0.000001');select.value='secant';select.dispatchEvent(new Event('change'));parameter('x0','-1');parameter('x1','1');await calculate();
        const failed=labels().length===3&&labels().some(label=>label.includes('not converged'))&&!labels().some(label=>label.includes('Approximate root'));
        expression('ln(x)');select.value='newton';select.dispatchEvent(new Event('change'));parameter('x0','-1');await calculate();
        const domain=labels().length===0&&document.querySelector('.result-summary dd').textContent==='—';
        document.querySelector('.solver-controls__reset').click();await wait(350);
        const reset=labels().length===0&&document.querySelector('.function-graph__status').textContent.includes('Enter a function');
        return {secant,rootMatches,navigation,appearance,invalidated,repeated,methodClears,newton,exact,suspicious,failed,domain,reset,curve:!!curve};
      } finally { window.fetch=original; }
    })()""")
    assert all(result.values()), result
    print("PASS: Live curve, genuine initial/root coordinates, repeated solves, Secant/Newton, exact root, suspicious residual, failed/domain solves, input invalidation, reset and appearance")


# Check request races.
def check_request_races(browser):
    result = browser.js("""(async () => {
      const {createWorkspaceState}=await import('/static/features/workspace/workspace-state.js');
      const {createWorkspaceController}=await import('/static/features/workspace/workspace-controller.js');
      const wait=()=>new Promise(resolve=>setTimeout(resolve,280));
      const deferred=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve}};
      const samples=[],solves=[],state=createWorkspaceState();
      const noop=()=>{},records={series:[],markers:[],status:''};
      const graph={setViewport:noop,setSeries:v=>records.series=v,setMarkers:v=>records.markers=v,setStatus:v=>records.status=v};
      const component={update:noop,setActive:noop,setValue:noop,setError:noop,setErrors:noop,setConnected:noop,setData:noop};
      const api={capabilities:{solver:true,sampling:true},sample:(_,{signal})=>{const d=deferred();samples.push({...d,signal});return d.promise},solve:(_,{signal})=>{const d=deferred();solves.push({...d,signal});return d.promise}};
      const controller=createWorkspaceController({state,api});
      controller.connect({header:component,navigation:component,editor:component,solver:{...component,validate:()=>({valid:true,errors:{},values:{x0:1,x1:2,tolerance:1e-6}})},graph,summary:component,table:component,setLayout:noop});
      const actions=controller.actions;
      const fixture={root:1.4142135623730954,functionValue:8.88e-16,iterations:6,converged:true,stoppingReason:'Tolerance',columns:[],rows:[],residualQuality:{absolute_residual:8.88e-16,below_tolerance:true},initialPoints:[{x:1,y:-1,role:'x0'},{x:2,y:2,role:'x1'}]};
      const view={xMin:-3,xMax:3,yMin:-2,yMax:2};
      actions.expressionChange('x^2-2');actions.viewportChange(view);await wait();
      const pending=actions.calculate();solves[0].resolve(fixture);await pending;
      const before=JSON.stringify(records.markers);
      samples[0].resolve({series:[{points:[{x:0,y:-2}]}],markers:[{x:0,y:-2,label:'sample point'}]});await Promise.resolve();await Promise.resolve();
      const merged=records.markers.length===4&&records.markers.some(m=>m.x===fixture.root&&m.y===0);
      actions.viewportChange({...view,xMin:-4});await wait();
      const preserved=records.markers.length===4&&solves.length===1;
      actions.expressionChange('x-2');
      samples[1].resolve({series:[{points:[{x:99,y:99}]}],markers:[{x:99,y:99}]});await Promise.resolve();await Promise.resolve();
      const staleSample=samples[1].signal.aborted&&records.series.length===0&&records.markers.length===0;
      await wait();samples[2].resolve({series:[{points:[{x:0,y:-2}]}]});await Promise.resolve();await Promise.resolve();
      const savedCurve=records.series, sampleCount=samples.length;
      actions.parameterChange('x0','3');actions.parameterChange('tolerance','0.001');
      const parameterCurve=records.series===savedCurve&&records.markers.length===0&&samples.length===sampleCount;
      const old=actions.calculate(),latest=actions.calculate();
      solves[1].resolve({...fixture,root:99});await old;
      const staleSolve=solves[1].signal.aborted&&state.get().calculation.status==='loading'&&records.markers.length===0;
      solves[2].resolve(fixture);await latest;
      const committed=state.get().calculation.snapshot.expression==='x-2'&&records.markers.length===3&&JSON.stringify(records.markers)===before;
      actions.viewportChange({...view,xMin:-5});await wait();
      const pendingReset=actions.calculate();actions.reset();
      solves[3].resolve(fixture);samples[3].resolve({series:[{points:[{x:9,y:9}]}]});await pendingReset;await Promise.resolve();
      const reset=state.get().calculation.result===null&&records.markers.length===0&&records.series.length===0&&solves[3].signal.aborted&&samples[3].signal.aborted;
      actions.expressionChange('x');actions.viewportChange(view);await wait();
      controller.destroy();state.destroy();samples[4].resolve({series:[{points:[{x:8,y:8}]}]});await Promise.resolve();await Promise.resolve();
      const destroyed=samples[4].signal.aborted&&records.series.length===0;
      return {merged,preserved,staleSample,parameterCurve,staleSolve,committed,reset,destroyed};
    })()""")
    assert all(result.values()), result
    print("PASS: Sampling/calculation marker merge, curve retention, aborted/late samples and solves, repeated solves, reset and teardown guards")


# Check graph geometry.
def check_graph_geometry(browser):
    result = browser.js("""(async () => {
      const {createFunctionGraph}=await import('/static/components/function-graph/function-graph.js');
      const graph=createFunctionGraph();graph.element.style.cssText='position:fixed;inset:0;width:500px;height:400px;z-index:30';document.body.append(graph.element);
      const settle=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      await settle();graph.setSeries([{points:[{x:-1,y:-3},{x:1,y:-3}]}]);
      graph.setMarkers([{x:1,y:1,role:'x0',label:'x₀'},{x:3,y:2,role:'x1',label:'x₁'},{x:2,y:0,role:'approximate-root',label:'Approximate root'}]);await settle();
      const before=graph.getViewport();graph.element.style.width='650px';graph.element.style.height='450px';await settle();
      const after=graph.getViewport();
      const resize=(after.xMax+after.xMin)/2===(before.xMax+before.xMin)/2&&(after.yMax+after.yMin)/2===(before.yMax+before.yMin)/2&&Math.abs((after.xMax-after.xMin)/650-(after.yMax-after.yMin)/450)<1e-12&&graph.element.querySelectorAll('li').length===3;
      const stable=JSON.stringify(graph.getViewport());graph.setMarkers([{x:30,y:10,role:'x0',label:'far initial point'},{x:35,y:0,role:'approximate-root',label:'far root'}]);
      const noAutoFit=stable===JSON.stringify(graph.getViewport());graph.element.querySelector('[data-action=fit]').click();await settle();
      const fitted=graph.getViewport();const fit=fitted.xMin<30&&fitted.xMax>35&&fitted.yMin<0&&fitted.yMax>10;
      graph.destroy();return {resize,noAutoFit,fit};
    })()""")
    assert all(result.values()), result
    print("PASS: Equal axis scale, center/zoom retention on resize, persistent markers and explicit Fit without automatic recentering")


# Record graph examples.
def record_graph_examples(browser):
    browser.viewport(1100, 850)
    browser.js("""(async () => {
      document.querySelector('.solver-controls__reset').click();
      const {expressionToLatex}=await import('/static/components/function-editor/expression-codec.js');
      for(const [selector,value] of [['.function-editor__input','x^2-2'],['.solver-controls__field--x0 input','1'],['.solver-controls__field--x1 input','2']]) {
        const input=document.querySelector(selector);if(input.matches('.function-editor__input')){input.setValue(expressionToLatex(value));input.dispatchEvent(new Event('input',{bubbles:true}))}else{input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}));}
      }
      document.querySelector('.solver-controls__calculate').click();
    })()""")
    browser.wait_for("document.querySelector('.result-summary').dataset.status==='success' && document.querySelector('.function-graph__status').hidden")
    for mode in ("light", "dark"):
        browser.js(f"document.querySelector('.app-header__appearance').click();document.querySelector('.brilyante[data-stone=fire]').click();document.querySelector('[data-preference=mode][data-value={mode}]').click();document.querySelector('.appearance-settings__close').click()")
        browser.settle()
        browser.screenshot(f"graph-markers-{mode}.png")
    browser.viewport(390, 844)
    browser.wait_for("document.querySelector('.function-graph__status').hidden")
    browser.settle()
    assert browser.js("document.documentElement.scrollWidth===innerWidth && document.querySelectorAll('.function-graph__legend li').length===3")
    browser.screenshot("graph-markers-mobile.png")
    print("PASS: Captured real curve/marker screenshots in light, dark and 390px layouts")


if __name__ == "__main__":
    check_static_assets()
    with Browser() as browser:
        check_request_races(browser)
        check_graph_geometry(browser)
        check_real_graph(browser)
        record_graph_examples(browser)
        assert not browser.errors, browser.errors
    print("PASS: No browser exceptions or failed requests")
