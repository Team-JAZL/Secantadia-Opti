# Verify trace geometry, opt-in iteration navigation and responsive graph rendering.
from browser_smoke import Browser, check_static_assets


# Check every plotted construction against an independent polynomial and the raw trace.
def check_construction_geometry(browser):
    result = browser.js("""(async () => {
      const {createCalculationIteration}=await import('/static/features/workspace/calculation-iteration.js');
      const {clipConstructionLine}=await import('/static/components/function-graph/graph-construction.js');
      const solve=async(method,expression='x^3-2*x-5',parameters={x0:2,x1:3,tolerance:1e-6})=>{
        const submitted={x0:parameters.x0,tolerance:parameters.tolerance,...(method==='secant'?{x1:parameters.x1}:{})};
        const response=await fetch('/api/solve',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({method,expression,parameters:submitted})});
        const result=await response.json();
        if(!response.ok)throw Error(JSON.stringify(result));
        return {status:'success',source:'solver',snapshot:{method},result};
      };
      const close=(a,b)=>Math.abs(a-b)<1e-10*Math.max(1,Math.abs(a),Math.abs(b));
      const checks={};
      for(const method of ['secant','newton']) {
        const calculation=await solve(method),{result}=calculation;
        checks[method+'Rows']=result.rows.every((row,index)=>{
          const scene=createCalculationIteration(calculation,{enabled:true,index});
          const points=scene.markers,next=points.at(-1),n=row.iteration;
          const current=points[method==='secant'?1:0];
          const {anchor,direction}=scene.construction;
          const clipped=clipConstructionLine(scene.construction,{xMin:-10,xMax:10,yMin:-20,yMax:20});
          return points.length===(method==='secant'?3:2)&&points[0].x===row.xi&&points[0].y===row.fxi&&
            close(points[0].y,row.xi**3-2*row.xi-5)&&points[0].projectToAxis&&
            (method==='newton'||(points[1].x===row.xi1&&points[1].y===row.fxi1&&points[1].projectToAxis))&&
            next.x===row[method==='secant'?'xi2':'xi1']&&next.y===0&&
            anchor.x===current.x&&anchor.y===current.y&&
            close((next.x-anchor.x)*direction.y,-anchor.y*direction.x)&&
            (method==='secant'||close(direction.y/direction.x,3*row.xi**2-2))&&
            clipped&&clipped.every(p=>close((p.x-anchor.x)*direction.y,(p.y-anchor.y)*direction.x))&&
            (index===result.rows.length-1?next.role==='approximate-root':next.role==='next-estimate'&&!next.label.includes('Approximate root'));
        });
        const base=createCalculationIteration(calculation);
        checks[method+'OptIn']=base.construction===null&&base.markers[0].projectToAxis;
        const original=JSON.stringify(calculation);
        createCalculationIteration(calculation,{enabled:true,index:9999});
        checks[method+'Immutable']=JSON.stringify(calculation)===original;
        const exact=await solve(method,'x-1',{x0:0,x1:2,tolerance:0.5});
        checks[method+'Exact']=!exact.result.rows[0].withinTolerance&&createCalculationIteration(exact,{enabled:true}).markers.at(-1).role==='approximate-root';
        const initial=await solve(method,'x-1',{x0:1,x1:2,tolerance:1e-6});
        checks[method+'Initial']=createCalculationIteration(initial,{enabled:true}).controls.rows.length===0&&createCalculationIteration(initial,{enabled:true}).construction===null;
        const failed=await solve(method,'sqrt(x)+x^2+1',{x0:method==='secant'?1:2,x1:2,tolerance:1e-6});
        const failure=createCalculationIteration(failed,{enabled:true,index:failed.result.rows.length-1});
        checks[method+'Failure']=failed.result.rows.length>0&&!failed.result.converged&&failure.markers.at(-1).role==='next-estimate'&&failure.controls.message.includes(failed.result.stoppingReason);
        const warning=await solve(method,'exp(100*x)',{x0:0,x1:0.01,tolerance:0.1});
        checks[method+'Warning']=warning.result.converged&&createCalculationIteration(warning,{enabled:true,index:warning.result.rows.length-1}).markers.at(-1).role==='next-estimate';
      }
      checks.vertical=JSON.stringify(clipConstructionLine({anchor:{x:1,y:0},direction:{x:0,y:1}},{xMin:-2,xMax:2,yMin:-3,yMax:3}))===JSON.stringify([{x:1,y:-3},{x:1,y:3}]);
      checks.horizontal=JSON.stringify(clipConstructionLine({anchor:{x:0,y:1},direction:{x:1,y:0}},{xMin:-2,xMax:2,yMin:-3,yMax:3}))===JSON.stringify([{x:-2,y:1},{x:2,y:1}]);
      checks.offscreen=clipConstructionLine({anchor:{x:4,y:0},direction:{x:0,y:1}},{xMin:-2,xMax:2,yMin:-3,yMax:3})===null;
      checks.degenerate=clipConstructionLine({anchor:{x:0,y:0},direction:{x:0,y:0}},{xMin:-2,xMax:2,yMin:-3,yMax:3})===null;
      const steep={anchor:{x:1,y:2},direction:{x:1e-300,y:1}};
      checks.steep=clipConstructionLine(steep,{xMin:-2,xMax:2,yMin:-3,yMax:3}).every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y));
      return checks;
    })()""")
    assert all(result.values()), result
    print("PASS: Every raw Secant/Newton step, line intercept/slope, terminal labels, exact roots, partial failures, residual warnings and clipped line edge cases")


# Exercise graph controls, table selection and state invalidation through actual UI events.
def check_iteration_interaction(browser):
    result = browser.js("""(async () => {
      const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
      const until=async check=>{for(let i=0;i<150;i++){if(check())return;await wait(30)}throw Error('Iteration UI timed out')};
      const {expressionToLatex}=await import('/static/components/function-editor/expression-codec.js');
      const edit=(selector,value)=>{const input=document.querySelector(selector);if(input.matches('.function-editor__input')){input.setValue(expressionToLatex(value));input.dispatchEvent(new Event('input',{bubbles:true}))}else{input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}))}};
      const parameter=(name,value)=>edit(`.solver-controls__field--${name} input`,value);
      const toggle=()=>document.querySelector('.graph-iterations input');
      const selector=()=>document.querySelector('.graph-iterations select');
      const labels=()=>[...document.querySelectorAll('.function-graph__legend li')].map(item=>item.textContent);
      const select=index=>{selector().value=String(index);selector().dispatchEvent(new Event('change',{bubbles:true}))};
      const method=value=>{const input=document.querySelector('.solver-controls select');input.value=value;input.dispatchEvent(new Event('change',{bubbles:true}))};
      const calculate=async()=>{document.querySelector('.solver-controls__calculate').click();await until(()=>document.querySelector('.result-summary').dataset.status==='success')};
      const original=globalThis.fetch,requests={solves:0,samples:0};
      globalThis.fetch=(url,...args)=>{if(url==='/api/solve')requests.solves++;if(url==='/api/sample')requests.samples++;return original(url,...args)};
      const checks={};
      try {
        document.querySelector('.solver-controls__reset').click();
        checks.empty=toggle().disabled&&document.querySelector('.graph-iterations__navigation').hidden;
        edit('.function-editor__input','x^3-2*x-5');parameter('x0','2');parameter('x1','3');
        await calculate();await until(()=>document.querySelector('.function-graph__status').hidden);
        checks.defaultOff=!toggle().checked&&!toggle().disabled&&document.querySelector('.function-graph__construction-key').hidden&&labels().some(label=>label.includes('Approximate root'));
        const base=document.querySelector('canvas').toDataURL();
        toggle().click();await wait(80);
        checks.first=selector().value==='0'&&labels()[0].startsWith('x₀ (2, -1)')&&labels()[1].startsWith('x₁ (3, 16)')&&labels()[2].startsWith('Next x₂')&&!labels().some(label=>label.includes('Approximate root'))&&document.querySelector('[data-step=previous]').disabled&&base!==document.querySelector('canvas').toDataURL();
        const calls={...requests};
        document.querySelector('[data-step=next]').click();
        checks.next=selector().value==='1'&&labels()[0].startsWith('x₁ (3, 16)')&&labels()[2].startsWith('Next x₃')&&document.querySelectorAll('.iteration-table__row--selected').length===1&&document.querySelector('.iteration-table__row--selected').dataset.position==='1';
        document.querySelector('.iteration-table tbody tr[data-position="2"] td[data-column=xi]').click();
        checks.row=selector().value==='2'&&labels()[0].startsWith('x₂');
        select(selector().options.length-1);
        checks.final=labels().at(-1).startsWith('Approximate root x₇')&&document.querySelector('[data-step=next]').disabled;
        document.querySelector('[data-step=previous]').click();
        checks.previous=!labels().some(label=>label.includes('Approximate root'));
        select(0);await wait(80);
        checks.cached=requests.solves===calls.solves&&requests.samples===calls.samples;
        toggle().click();
        const disabledLabels=JSON.stringify(labels());
        document.querySelector('.iteration-table tbody tr[data-position="2"]').click();
        checks.off=document.querySelector('.function-graph__construction-key').hidden&&document.querySelectorAll('.iteration-table td button').length===0&&disabledLabels===JSON.stringify(labels())&&labels().some(label=>label.includes('Approximate root'));
        method('newton');await calculate();toggle().click();
        checks.newton=labels().length===2&&labels()[0].startsWith('x₀ (2, -1)')&&labels()[1].startsWith('Next x₁ (2.1, 0)')&&document.querySelector('.function-graph__construction-key').textContent.includes('Tangent line');
        document.querySelector('.iteration-table tbody tr[data-position="1"] button').click();
        checks.newtonRow=selector().value==='1'&&labels()[0].startsWith('x₁');
        parameter('tolerance','0.00001');
        checks.stale=toggle().disabled&&labels().length===0&&document.querySelector('.function-graph__construction-key').hidden&&document.querySelectorAll('.iteration-table tbody tr').length===0;
        await calculate();
        checks.restart=toggle().checked&&selector().value==='0'&&labels()[1].startsWith('Next x₁');
        document.querySelector('.solver-controls__sample-button').click();
        checks.sample=toggle().disabled&&labels().length===0&&document.querySelector('.function-graph__construction-key').hidden;
        edit('.function-editor__input','x-2');parameter('x0','2');await calculate();
        checks.exactInitial=toggle().disabled&&labels().some(label=>label.includes('Approximate root'))&&document.querySelector('.function-graph__construction-key').hidden;
        document.querySelector('.solver-controls__reset').click();
        checks.reset=toggle().disabled&&labels().length===0&&document.querySelector('.function-graph__construction-key').hidden;
      } finally {globalThis.fetch=original}
      return checks;
    })()""")
    assert all(result.values()), result
    print("PASS: Opt-in, previous/next/select, row selection, cached navigation, root labels, method changes, input invalidation, samples, zero updates and reset")


# Capture readable step controls and plot constructions in desktop and mobile themes.
def check_iteration_layout(browser):
    browser.viewport(1400, 900)
    browser.js("""(async () => {
      const {expressionToLatex}=await import('/static/components/function-editor/expression-codec.js');
      for(const [selector,value] of [['.function-editor__input','x^2-2'],['.solver-controls__field--x0 input','1'],['.solver-controls__field--x1 input','2']]) {
        const input=document.querySelector(selector);if(input.matches('.function-editor__input')){input.setValue(expressionToLatex(value));input.dispatchEvent(new Event('input',{bubbles:true}))}else{input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}));}
      }
      document.querySelector('.solver-controls__calculate').click();
    })()""")
    browser.wait_for("document.querySelector('.result-summary').dataset.status==='success'&&document.querySelector('.function-graph__status').hidden")
    browser.js("if(!document.querySelector('.graph-iterations input').checked)document.querySelector('.graph-iterations input').click()")
    for mode in ("light", "dark"):
        browser.js(f"document.querySelector('.app-header__appearance').click();document.querySelector('.brilyante[data-stone=water]').click();document.querySelector('[data-preference=mode][data-value={mode}]').click();document.querySelector('.appearance-settings__close').click()")
        browser.settle()
        browser.screenshot(f"graph-iterations-{mode}.png")
    browser.js("(() => {const method=document.querySelector('.solver-controls select');method.value='newton';method.dispatchEvent(new Event('change'));document.querySelector('.solver-controls__calculate').click()})()")
    browser.wait_for("document.querySelector('.result-summary').dataset.status==='success'&&document.querySelector('.function-graph__status').hidden")
    browser.settle()
    browser.screenshot("graph-iterations-newton.png")
    browser.js("(() => {const steps=document.querySelector('.graph-iterations select');steps.value=String(steps.options.length-1);steps.dispatchEvent(new Event('change'))})()")
    browser.settle()
    browser.screenshot("graph-iterations-converged.png")
    browser.js("(() => {const method=document.querySelector('.solver-controls select');method.value='secant';method.dispatchEvent(new Event('change'));document.querySelector('.solver-controls__calculate').click()})()")
    browser.wait_for("document.querySelector('.result-summary').dataset.status==='success'&&document.querySelector('.function-graph__status').hidden")
    for width in (390, 320):
        browser.viewport(width, 844)
        browser.settle()
        assert browser.js("document.documentElement.scrollWidth===innerWidth&&document.querySelector('.graph-iterations select').getBoundingClientRect().width>40")
        browser.wait_for("document.querySelector('.function-graph__status').hidden")
        browser.screenshot(f"graph-iterations-{width}px-workspace.png")
        browser.js("document.querySelector('.app-header__menu').click();document.querySelector('.app-header__keyboard').click();document.querySelector('[data-action=fit]').click()")
        browser.wait_for("document.querySelector('.function-graph__status').hidden")
        browser.settle()
        assert browser.js("(() => {const box=document.querySelector('.workspace__graph').getBoundingClientRect(),controls=document.querySelector('.graph-iterations').getBoundingClientRect();return controls.left>=box.left&&controls.right<=box.right&&controls.top>=box.top&&controls.bottom<=box.bottom})()")
        browser.screenshot(f"graph-iterations-{width}px.png")
        browser.js("document.querySelector('.app-header__menu').click();document.querySelector('.app-header__keyboard').click()")
    print("PASS: Theme and narrow-screen iteration control layout")


if __name__ == "__main__":
    check_static_assets()
    with Browser() as browser:
        check_construction_geometry(browser)
        check_iteration_interaction(browser)
        check_iteration_layout(browser)
        assert not browser.errors, browser.errors
    print("PASS: No browser errors or unexpected failed requests")
