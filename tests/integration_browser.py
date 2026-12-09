# Phase 08: real API workflows plus isolated contract and lifecycle checks.
from browser_smoke import Browser, check_static_assets


# Check boundary contracts.
def check_boundary_contracts(browser):
    result = browser.js("""(async () => {
      const {validateParameters}=await import('/static/features/calculator/parameter-validation.js');
      const {isSolverResult,isSampleData}=await import('/static/js/api-contracts.js');
      const {createApi,ApiRequestError,BackendUnavailableError}=await import('/static/js/api.js');
      const {mountWorkspace}=await import('/static/features/workspace/workspace.js');
      const {expressionToLatex}=await import('/static/components/function-editor/expression-codec.js');
      const defaults={x0:'1',x1:'2',tolerance:'1e-6'};
      const invalid=['','  ','0x10','0b10','0o10','Infinity','-Infinity','NaN','2px','2e','1 2','--2','1e309'];
      const valid=['+2','-2.5','.5','2.','-.5e+2','+2E-3','  +2.5e0  '];
      const numbers=invalid.every(x0=>!validateParameters('secant',{...defaults,x0}).valid)&&
        valid.every(x0=>validateParameters('secant',{...defaults,x0}).valid)&&
        ['0','-1','1e-400'].every(tolerance=>!validateParameters('secant',{...defaults,tolerance}).valid)&&
        validateParameters('newton',{...defaults,x1:'ignored'}).valid;
      const request={expression:'x^2-2',method:'secant',parameters:{x0:1,x1:2,tolerance:1e-6}};
      const response=await fetch('/api/solve',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)});
      const good=await response.json();
      const corrupt=[d=>d.iterations++,d=>d.root=null,d=>d.rows[0].xi=Infinity,d=>d.rows[0].error=NaN,
        d=>d.rows[0].withinTolerance='TRUE',d=>d.rows[0].iteration=8,d=>d.columns[0].key='wrong',
        d=>d.stopCode=42,d=>d.stopCode='domain_error',d=>d.absoluteStep=-1,d=>d.absoluteStep=4,d=>d.residualWarning='yes',d=>d.residualWarning=true,
        d=>d.residualQuality.absolute_residual=Infinity,d=>d.initialPoints[0].y=NaN,d=>d.internal={value:Infinity},
        d=>d.computationTimeMs=-1,d=>d.computationTimeMs=Infinity,d=>d.computationTimeMs=null,d=>d.computationTimeMs='1'];
      const shapes=isSolverResult(good,'secant')&&corrupt.every(change=>{const d=structuredClone(good);change(d);return !isSolverResult(d,'secant')});
      const unavailable={root:null,functionValue:null,iterations:0,converged:false,stoppingReason:'Undefined initial value',stopCode:'domain_error',absoluteStep:null,columns:[],rows:[]};
      const nullable=isSolverResult(unavailable,'newton')&&!isSolverResult({...unavailable,converged:true},'newton');
      const samples=isSampleData({series:[{points:[{x:0,y:1},null]}]})&&!isSampleData({series:[{points:[{x:0,y:Infinity}]}]})&&
        !isSampleData({series:[],internal:{value:NaN}});
      const original=globalThis.fetch;let calls=0,metadata=false,offline=false,rejected=false,malformed=false,isolated=false;
      try {
        globalThis.fetch=async()=>{calls++;return {ok:false,status:422,json:async()=>({error:'Check the second guess',code:'invalid_solver_request',field:'x1',position:3})}};
        try {await createApi({solverUrl:'/fixture'}).solve(request)} catch(e) {metadata=e instanceof ApiRequestError&&e.status===422&&e.field==='x1'&&e.position===3&&e.code==='invalid_solver_request'}
        const before=calls;
        try {await createApi().solve(request)} catch(e) {offline=e instanceof BackendUnavailableError&&calls===before}
        try {await createApi({solverUrl:'/fixture'}).solve({...request,parameters:{...request.parameters,maxIterations:20}})} catch(e) {rejected=calls===before}
        const host=document.createElement('div');host.style.cssText='position:fixed;inset:0';document.body.append(host);
        const unmount=mountWorkspace(host);
        try {
          const input=host.querySelector('.function-editor__input');input.setValue(expressionToLatex('x^2-2'));input.dispatchEvent(new Event('input',{bubbles:true}));
          host.querySelector('.solver-controls__calculate').click();
          isolated=calls===before&&host.querySelector('.result-summary').dataset.status==='unavailable'&&
            !host.querySelector('.solver-controls__connection').hidden&&host.querySelector('.function-editor__syntax').textContent.includes('when connected')&&
            host.querySelector('.workspace__integration-note').textContent.includes('not connected');
        } finally {unmount();host.remove()}
        globalThis.fetch=async()=>({ok:true,json:async()=>({...good,iterations:999})});
        try {await createApi({solverUrl:'/fixture'}).solve(request)} catch(e) {malformed=e.message.includes('expected result format')}
      } finally {globalThis.fetch=original}
      return {numbers,shapes,nullable,samples,metadata,offline,rejected,malformed,isolated};
    })()""")
    assert all(result.values()), result
    print("PASS: Decimal/scientific input, finite response/trace contracts, nullable failures, structured API errors and unavailable adapters")


# Check live input workflow.
def check_live_input_workflow(browser):
    result = browser.js("""(async () => {
      const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
      const until=async check=>{for(let i=0;i<150;i++){if(check())return;await wait(20)}throw new Error('Integration workflow timed out')};
      const {expressionToLatex}=await import('/static/components/function-editor/expression-codec.js');
      const original=globalThis.fetch,requests=[];
      globalThis.fetch=async(url,options)=>{const r=await original(url,options);if(url==='/api/solve')requests.push({request:JSON.parse(options.body),status:r.status,result:await r.clone().json()});return r};
      const edit=(selector,value)=>{const el=document.querySelector(selector);if(el.matches('.function-editor__input')){let latex;try{latex=expressionToLatex(value)}catch{latex=value}el.setValue(latex);el.dispatchEvent(new Event('input',{bubbles:true}))}else{el.value=value;el.dispatchEvent(new Event('input',{bubbles:true}))}};
      const expression=value=>edit('.function-editor__input',value),parameter=(key,value)=>edit(`.solver-controls__field--${key} input`,value);
      const method=value=>{const el=document.querySelector('.solver-controls__select');el.value=value;el.dispatchEvent(new Event('change'))};
      const status=()=>document.querySelector('.result-summary').dataset.status;
      const rows=()=>document.querySelectorAll('.iteration-table tbody tr').length;
      const markers=()=>document.querySelectorAll('.function-graph__legend li').length;
      const calculate=async expected=>{document.querySelector('.solver-controls__calculate').click();await until(()=>status()===expected)};
      const bound=()=>{const {result:r}=requests.at(-1);const time=document.querySelector('.result-summary__time');return rows()===r.iterations&&Number(document.querySelectorAll('.result-summary dd')[2].textContent)===r.iterations&&r.iterations===r.rows.length&&Number.isFinite(r.computationTimeMs)&&r.computationTimeMs>=0&&time?.textContent===`${r.computationTimeMs.toFixed(6)} ms`&&time.previousElementSibling.textContent==='Computation time'};
      try {
        document.querySelector('.solver-controls__reset').click();
        expression('x^2-2');parameter('x0','+1e0');parameter('x1','2.');parameter('tolerance','1e-6');
        document.querySelector('.math-keyboard__key[data-action=enter]').click();
        const input=document.querySelector('.solver-controls__field--x0 input');input.focus();
        const event=new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true});input.dispatchEvent(event);
        await wait(350);
        const navigation=requests.length===0&&event.defaultPrevented&&document.activeElement===document.querySelector('.solver-controls__field--x1 input');
        await calculate('success');
        const secant=requests.length===1&&requests[0].status===200&&requests[0].result.converged&&bound()&&markers()===3;
        parameter('x1','7.25');method('newton');
        const cleared=status()==='stale'&&rows()===0&&markers()===0&&document.querySelector('.result-summary__values').hidden;
        await calculate('success');
        const newton=requests.at(-1).request.method==='newton'&&!Object.hasOwn(requests.at(-1).request.parameters,'x1')&&bound()&&markers()===2;
        method('secant');
        const hiddenGuess=document.querySelector('.solver-controls__field--x1 input').value==='7.25';
        const before=requests.length;
        parameter('x0','0x10');await calculate('invalid');
        const numeric=requests.length===before&&document.querySelector('.solver-controls__field--x0 input').getAttribute('aria-invalid')==='true';
        parameter('x0','2');parameter('x1','2');await calculate('invalid');
        const field=requests.at(-1).status===400&&requests.at(-1).result.field==='x1'&&document.querySelector('.solver-controls__field--x1 input').getAttribute('aria-invalid')==='true';
        const beforeSyntax=requests.length;expression('sin(');parameter('x1','3');await calculate('invalid');
        const syntax=requests.length===beforeSyntax&&document.querySelector('.workspace').dataset.activePanel==='function'&&
          document.querySelector('.function-editor__input').getAttribute('aria-invalid')==='true'&&!document.querySelector('.function-editor__error').hidden;
        let partial=true;
        for(const name of ['secant','newton']) {
          method(name);expression('sqrt(x)+x^2+1');parameter('x0',name==='secant'?'1':'2');parameter('x1','2');
          await calculate('success');const r=requests.at(-1).result;
          partial&&=requests.at(-1).status===200&&!r.converged&&r.stopCode==='domain_error'&&r.rows.length>0&&bound()&&markers()>0&&
            document.querySelector('.result-summary__status').textContent==='Did not converge';
        }
        method('secant');expression('x^2-1');parameter('x0','1');parameter('x1','1');await calculate('success');
        const exact=requests.at(-1).result.iterations===0&&requests.at(-1).result.absoluteStep===null&&rows()===0&&markers()===3&&bound();
        const count=requests.length;
        document.querySelector('.solver-controls__sample-button').click();await wait(300);
        const preview=requests.length===count&&!document.querySelector('.result-summary__notice').hidden&&markers()===0&&!document.querySelector('.result-summary__time');
        document.querySelector('.app-header__appearance').click();document.querySelector('.brilyante[data-stone=water]').click();document.querySelector('[data-preference=mode][data-value=dark]').click();document.querySelector('.appearance-settings__close').click();
        document.querySelector('[data-action=in]').click();await wait(350);
        const incidental=requests.length===count;
        document.querySelector('.solver-controls__reset').click();await wait(300);
        const reset=status()==='idle'&&document.querySelector('.function-editor__input').getValue('latex')===''&&document.querySelector('.solver-controls__select').value==='secant'&&
          document.querySelector('.solver-controls__field--x1 input').value==='3'&&rows()===0&&markers()===0&&document.documentElement.dataset.element==='water'&&document.documentElement.dataset.mode==='dark';
        const publicFields=requests.every(({request:r})=>Object.keys(r).sort().join(',')==='expression,method,parameters'&&Object.keys(r.parameters).sort().join(',')===(r.method==='secant'?'tolerance,x0,x1':'tolerance,x0'))&&
          document.querySelectorAll('.solver-controls__fields input').length===3;
        const help=!document.querySelector('.function-editor__syntax').textContent.includes('when connected');
        return {navigation,secant,cleared,newton,hiddenGuess,numeric,field,syntax,partial,exact,preview,incidental,reset,publicFields,help};
      } finally {globalThis.fetch=original}
    })()""")
    assert all(result.values()), result
    print("PASS: Calculate-only real solves, both methods, measured milliseconds, field/syntax errors, partial traces, exact roots, untimed previews, input invalidation, reset and appearance preservation")


# Check validation and cleanup races.
def check_validation_and_cleanup_races(browser):
    result = browser.js("""(async () => {
      const {createWorkspaceState}=await import('/static/features/workspace/workspace-state.js');
      const {createWorkspaceController}=await import('/static/features/workspace/workspace-controller.js');
      const {createFunctionEditor}=await import('/static/components/function-editor/function-editor.js');
      const {createWorkspacePlot}=await import('/static/features/workspace/workspace-plot.js');
      const {createApi}=await import('/static/js/api.js');
      const noop=()=>{},state=createWorkspaceState(),solves=[];let valid=true;
      const component={update:noop,setActive:noop,setValue:noop,setError:noop,setErrors:noop,setConnected:noop,setData:noop,setViewport:noop,setSeries:noop,setMarkers:noop,setStatus:noop,focusFirstError:noop};
      const api={capabilities:{solver:true,sampling:false},solve:(_,{signal})=>new Promise(resolve=>solves.push({signal,resolve}))};
      const controller=createWorkspaceController({state,api});
      controller.connect({header:component,navigation:component,editor:component,solver:{...component,validate:()=>({valid,errors:{},values:{x0:1,x1:2,tolerance:1e-6}})},graph:component,summary:component,table:component,setLayout:noop});
      controller.actions.expressionChange('x^2-2');
      const old=controller.actions.calculate();valid=false;await controller.actions.calculate();
      solves[0].resolve({root:1,functionValue:0,iterations:0,converged:true,stoppingReason:'Fixture',columns:[],rows:[]});await old;
      const invalidWins=solves[0].signal.aborted&&state.get().calculation.status==='invalid'&&state.get().calculation.result===null;
      valid=true;const pending=controller.actions.calculate();controller.destroy();
      solves[1].resolve({root:1,functionValue:0,iterations:0,converged:true,stoppingReason:'Fixture',columns:[],rows:[]});await pending;
      const destroyed=solves[1].signal.aborted&&state.get().calculation.result===null;
      state.destroy();
      const resetState=createWorkspaceState(),view={xMin:-2,xMax:2,yMin:-1,yMax:1};
      const offline=createWorkspaceController({state:resetState,api:createApi()});
      offline.connect({header:component,navigation:component,editor:component,solver:component,graph:component,summary:component,table:component,setLayout:noop});
      resetState.update({viewport:view,activePanel:'iterations',keyboardVisible:false,panelCollapsed:true});offline.actions.reset();
      const resetView=resetState.get().viewport===view&&resetState.get().activePanel==='iterations'&&!resetState.get().keyboardVisible&&resetState.get().panelCollapsed;
      offline.destroy();resetState.destroy();
      const editor=createFunctionEditor();editor.setError('Solver expression error','solver');
      const graph={setSeries:noop,setMarkers:noop,setStatus:noop};
      const plot=createWorkspacePlot({api:{capabilities:{sampling:true},sample:async()=>({series:[]})},graph,editor});
      plot.schedule({expression:'x',viewport:view});await new Promise(resolve=>setTimeout(resolve,300));
      const scopedErrors=editor.element.querySelector('.function-editor__error').textContent==='Solver expression error';
      editor.setError('');plot.destroy();editor.destroy();
      return {invalidWins,destroyed,resetView,scopedErrors};
    })()""")
    assert all(result.values()), result
    print("PASS: Invalid submission supersedes pending solve, destroy guards, reset preserves view/navigation and sampling cannot erase solver errors")


if __name__ == "__main__":
    check_static_assets()
    with Browser() as browser:
        check_boundary_contracts(browser)
        check_live_input_workflow(browser)
        check_validation_and_cleanup_races(browser)
        assert not browser.errors, browser.errors
        print("PASS: No browser exceptions or unexpected HTTP/asset failures")
