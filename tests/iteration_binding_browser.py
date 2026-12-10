# Phase 07: live API/table/summary/marker agreement and safe presentation.
import json

from browser_smoke import Browser, check_static_assets
from test_table_schemas import EXPECTED_COLUMNS


# Check presentation contract.
def check_presentation_contract(browser):
    result = browser.js("""(async () => {
      const {createIterationColumns}=await import('/static/features/calculator/method-config.js');
      const {bindCalculationResult}=await import('/static/features/calculator/calculation-presentation.js');
      const {createIterationTable}=await import('/static/components/iteration-table/iteration-table.js');
      const {createResultSummary}=await import('/static/components/result-summary/result-summary.js');
      const {createCalculationMarkers}=await import('/static/features/workspace/calculation-markers.js');
      const {formatValue}=await import('/static/js/format-value.js');
      const table=createIterationTable(),summary=createResultSummary();
      const host=document.createElement('div');host.append(table.element,summary.element);document.body.append(host);
      try {
        const generic={columns:[{key:'n',label:'Update'},{key:'x',label:'Estimate'}],rows:[{n:0,x:1.25,internal:99}]};
        const bound=bindCalculationResult(generic,{method:'secant',parameters:{tolerance:1e-6}});
        table.setData(bound.columns,bound.rows);
        const compatibility=bound.columns===generic.columns&&bound.rows===generic.rows&&
          table.element.querySelectorAll('th').length===2&&table.element.querySelectorAll('td').length===2;
        const malicious='<img src=x onerror="globalThis.injected=true">';
        const columns=createIterationColumns('newton',0.125);
        table.setData(columns,[{iteration:0,xi:malicious,fxi:-0.000000000123,dfxi:1,xi1:1,error:0.125,withinTolerance:false,internal:malicious}]);
        summary.update({status:'success',result:{root:null,functionValue:null,iterations:0,converged:false,stoppingReason:malicious}});
        const safe=!host.querySelector('img')&&!globalThis.injected&&table.element.textContent.includes(malicious)&&summary.element.textContent.includes(malicious);
        const nulls=[...summary.element.querySelectorAll('dd')].map(cell=>cell.textContent).join('|')==='—|—|0';
        const bool=table.element.querySelector('td:last-child').textContent==='FALSE';
        const tiny=table.element.querySelector('[data-column=fxi]').textContent==='f(xᵢ)'&&
          table.element.querySelector('td[data-column=fxi]').textContent==='-1.23E-10'&&formatValue(5e-324)==='5E-324'&&formatValue(1e9)==='1E9';
        table.setData(columns,[{iteration:0,error:0.125,withinTolerance:true}]);
        const suppliedBoolean=table.element.querySelector('td:last-child').textContent==='TRUE';
        columns[0].label='Changed';
        const independent=createIterationColumns('newton',0.25)[0].label==='Iteration';
        const fixture={root:1,functionValue:-1e-20,iterations:0,converged:true,stoppingReason:'Solver reason',residualQuality:{absolute_residual:1e-20,below_tolerance:false}};
        summary.update({status:'success',result:fixture});
        const diagnostic=!summary.element.querySelector('.result-summary__warning').hidden&&summary.element.querySelector('dd:nth-of-type(2)').textContent==='-1E-20'&&
          !createCalculationMarkers({status:'success',result:fixture}).some(marker=>marker.role==='approximate-root');
        const unknown={...fixture,residualQuality:undefined};
        const noRecheck=createCalculationMarkers({status:'success',snapshot:{parameters:{tolerance:1}},result:unknown})[0].role==='last-estimate';
        const failed={...fixture,converged:false,residualQuality:{below_tolerance:true}};
        const failure=createCalculationMarkers({status:'success',result:failed})[0].role==='last-estimate';
        summary.update({status:'success',result:{...fixture,residualQuality:{below_tolerance:true}}});
        const cleared=summary.element.querySelector('.result-summary__warning').hidden;
        return {compatibility,safe,nulls,bool,tiny,suppliedBoolean,independent,diagnostic,noRecheck,failure,cleared};
      } finally {table.destroy();summary.destroy();host.remove();}
    })()""")
    assert all(result.values()), result
    print("PASS: Generic adapter compatibility, safe text, nullable/signed summary, tiny numbers and solver-owned diagnostics")


# Install live probe.
def install_live_probe(browser):
    browser.js("""(() => {
      const original=globalThis.fetch;
      const probe=globalThis.iterationBindingTest={original,solves:0,result:null,request:null};
      globalThis.fetch=async(url,options)=>{
        const response=await original(url,options);
        if(url==='/api/solve') {probe.solves++;probe.request=JSON.parse(options.body);probe.result=await response.clone().json();}
        return response;
      };
      probe.edit=(selector,value)=>{const input=document.querySelector(selector);if(input.matches('.function-editor__input')){input.setValue(value);input.dispatchEvent(new Event('input',{bubbles:true}))}else{input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}));}};
      probe.method=method=>{const select=document.querySelector('.solver-controls__select');select.value=method;select.dispatchEvent(new Event('change'));};
    })()""")


# Calculate.
def calculate(browser, method, expression="x^3-2*x-5", x0="2", x1="3", tolerance="0.000001"):
    browser.js(f"""(async () => {{
      const {{expressionToLatex}}=await import('/static/components/function-editor/expression-codec.js');
      const p=iterationBindingTest;p.method({json.dumps(method)});
      const input=document.querySelector('.function-editor__input');input.setValue(expressionToLatex({json.dumps(expression)}));input.dispatchEvent(new Event('input',{{bubbles:true}}));
      for(const [key,value] of Object.entries({json.dumps(dict(x0=x0, x1=x1, tolerance=tolerance))})) p.edit(`.solver-controls__field--${{key}} input`,value);
      document.querySelector('.solver-controls__calculate').click();
    }})()""")
    browser.wait_for("document.querySelector('.result-summary').dataset.status==='success'")


# Assert bound result.
def assert_bound_result(browser, method):
    expected = EXPECTED_COLUMNS[method]
    result = browser.js("""(async () => {
      const {createIterationColumns}=await import('/static/features/calculator/method-config.js');
      const {createCalculationMarkers}=await import('/static/features/workspace/calculation-markers.js');
      const {formatValue}=await import('/static/js/format-value.js');
      const {result:r,request}=iterationBindingTest;
      const headers=[...document.querySelectorAll('.iteration-table th')];
      const rows=[...document.querySelectorAll('.iteration-table tbody tr')];
      const columns=createIterationColumns(request.method,request.parameters.tolerance);
      const schema=JSON.stringify(headers.map(cell=>({key:cell.dataset.column,label:cell.textContent,title:cell.title})))===
        JSON.stringify(columns.map(column=>({key:column.key,label:column.label,title:column.title||''})));
      const rawKeys=Object.keys(r.rows[0]||{}).sort();
      const cells=rows.every((row,index)=>row.cells.length===columns.length&&columns.every((column,col)=>
        row.cells[col].textContent===formatValue(r.rows[index][column.key])));
      const summary=[...document.querySelectorAll('.result-summary dd')];
      const agreement=summary[0].textContent===formatValue(r.root)&&summary[1].textContent===formatValue(r.functionValue)&&summary[2].textContent===String(r.iterations)&&
        (r.root===null||summary[0].title===String(r.root))&&document.querySelector('.result-summary__reason').textContent===r.stoppingReason;
      const status=document.querySelector('.result-summary__status').textContent===(r.converged?'Converged':'Did not converge');
      const warning=document.querySelector('.result-summary__warning').hidden===!r.residualWarning;
      const markers=createCalculationMarkers({status:'success',source:'solver',result:r});
      const terminalKey=request.method==='secant'?'xi2':'xi1';
      const last=r.rows.at(-1),terminal=!last||(last[terminalKey]===r.root&&rows.at(-1).querySelector(`[data-column=${terminalKey}]`).textContent===summary[0].textContent);
      const root=markers.find(marker=>marker.role==='approximate-root'),estimate=markers.find(marker=>marker.role==='last-estimate');
      const marker=r.converged&&r.residualQuality.satisfactory===true ? root?.x===r.root&&root.y===0 : !root&&(r.root===null||estimate?.x===r.root&&estimate.y===r.functionValue);
      const legend=[...document.querySelectorAll('.function-graph__legend li')].map(item=>item.textContent);
      const liveLegend=legend.some(text=>text.includes('Approximate root'))===Boolean(root);
      return {schema,cells,agreement,status,warning,terminal,marker,liveLegend,rawKeys,headers:headers.map(cell=>[cell.dataset.column,cell.textContent]),count:rows.length,iterations:r.iterations,stopCode:r.stopCode};
    })()""")
    for check in ("schema", "cells", "agreement", "status", "warning", "terminal", "marker", "liveLegend"):
        assert result[check], (method, check, result)
    assert result["count"] == result["iterations"], result
    assert result["headers"][:-1] == [list(column) for column in expected[:-1]], result
    if result["count"]:
        assert result["rawKeys"] == sorted(key for key, _ in expected), result
    return result


# Check live binding.
def check_live_binding(browser):
    browser.viewport(1400, 900)
    install_live_probe(browser)
    try:
        for method in EXPECTED_COLUMNS:
            calculate(browser, method, tolerance="0.00000100")
            result = assert_bound_result(browser, method)
            assert result["headers"][-1] == ["withinTolerance", "0.000001"]
            calculate(browser, method, "x-1", "0", "2", "1")
            assert_bound_result(browser, method)
            assert browser.js("document.querySelector('.iteration-table tbody tr:last-child td:last-child').textContent==='TRUE'")
            calculate(browser, method, "x^2+x-1" if method == "secant" else "x^2-2", "0" if method == "secant" else "2", "1", "0.5")
            result = assert_bound_result(browser, method)
            assert result["count"] == 1 and result["stopCode"] == "tolerance"
            assert browser.js("document.querySelector('.iteration-table tbody tr:last-child td:last-child').textContent==='TRUE'&&document.querySelector('.iteration-table th:last-child').title.includes('less than or equal to')")
            calculate(browser, method, "x^2-1", "1", "2")
            result = assert_bound_result(browser, method)
            assert result["count"] == 0 and result["stopCode"] == "exact_zero"
            assert browser.js("!document.querySelector('.iteration-table__empty').hidden&&document.querySelector('.iteration-table__empty h3').textContent==='No updates required'&&document.querySelector('.iteration-table__empty p').textContent.includes('initial guess')")
            calculate(browser, method, "sqrt(x)+x^2+1", "1" if method == "secant" else "2", "2")
            result = assert_bound_result(browser, method)
            assert result["count"] > 0 and result["stopCode"] == "domain_error"
        calculate(browser, "newton", "ln(x)", "-1")
        result = assert_bound_result(browser, "newton")
        assert result["count"] == 0
        assert browser.js("[...document.querySelectorAll('.result-summary dd')].slice(0,2).every(cell=>cell.textContent==='—')&&document.querySelector('.iteration-table__empty h3').textContent==='No completed updates'")
        calculate(browser, "newton", "exp(100*x)", "0", tolerance="0.1")
        assert_bound_result(browser, "newton")
        assert browser.js("document.querySelector('.result-summary__status').textContent==='Converged'&&!document.querySelector('.result-summary__warning').hidden")
        calculate(browser, "newton", "x+1e20", "1", tolerance="0.000001")
        assert_bound_result(browser, "newton")
        print("PASS: Both live schemas, numeric tolerance header, inclusive equality, exact initial roots, partial/domain failures and residual warnings")
        check_long_traces_and_layout(browser)
        check_sample_and_reset(browser)
    finally:
        browser.js("globalThis.fetch=iterationBindingTest.original;delete globalThis.iterationBindingTest")


# Scroll to last update.
def scroll_to_last_update(browser):
    browser.js("document.querySelector('.iteration-table__scroll').focus()")
    browser.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "End", "code": "End", "windowsVirtualKeyCode": 35, "nativeVirtualKeyCode": 35, "modifiers": 2})
    browser.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "End", "code": "End", "windowsVirtualKeyCode": 35, "nativeVirtualKeyCode": 35, "modifiers": 2})
    browser.wait_for("(() => {const s=document.querySelector('.iteration-table__scroll'),r=document.querySelector('.iteration-table tbody tr:last-child').getBoundingClientRect(),panel=document.querySelector('.workspace__panel-body').getBoundingClientRect();return s.scrollTop>0&&r.bottom<=s.getBoundingClientRect().bottom+1&&r.bottom<=panel.bottom&&r.top>=panel.top})()")


# Check long traces and layout.
def check_long_traces_and_layout(browser):
    for method, tolerance, count in (("secant", "1e-16", 76), ("newton", "1e-20", 67)):
        calculate(browser, method, "x^2", "1", "2", tolerance)
        result = assert_bound_result(browser, method)
        assert result["count"] == count
        browser.js("document.querySelectorAll('.navigation-rail__item')[2].click()")
        browser.settle()
        assert browser.js("(() => {const s=document.querySelector('.iteration-table__scroll'),hint=document.querySelector('.iteration-table__scroll-hint');return document.documentElement.scrollWidth===innerWidth&&(s.scrollWidth>s.clientWidth)===!hint.hidden&&!s.contains(document.querySelector('.iteration-table__heading'))})()")
        assert browser.js("document.querySelector('.iteration-table tbody tr:last-child [data-column=error]').textContent.includes('E-')")
        scroll_to_last_update(browser)
        browser.screenshot(f"iterations-live-{method}-desktop.png")
        for width in (390, 320):
            browser.viewport(width, 844)
            browser.settle()
            assert browser.js("document.documentElement.scrollWidth===innerWidth&&document.querySelector('.iteration-table__scroll').scrollWidth>document.querySelector('.iteration-table__scroll').clientWidth&&!document.querySelector('.iteration-table__scroll-hint').hidden")
            scroll_to_last_update(browser)
            browser.js("document.querySelector('.iteration-table__scroll').scrollLeft=100000")
            browser.settle()
            assert browser.js("(() => {const s=document.querySelector('.iteration-table__scroll'),last=document.querySelector('.iteration-table tbody tr:last-child'),pinned=last.cells[0].getBoundingClientRect(),panel=document.querySelector('.workspace__panel-body').getBoundingClientRect();return s.scrollLeft>0&&Math.abs(pinned.left-s.getBoundingClientRect().left)<2&&last.cells[last.cells.length-1].getBoundingClientRect().right<=s.getBoundingClientRect().right+1&&pinned.bottom<=panel.bottom&&pinned.top>=panel.top})()")
            browser.screenshot(f"iterations-live-{method}-{width}px.png")
        browser.viewport(1400, 900)
        browser.settle()
    print("PASS: All 76 Secant/67 Newton updates, scientific steps, keyboard access to terminal rows and horizontal mobile scrolling")


# Check sample and reset.
def check_sample_and_reset(browser):
    for method in EXPECTED_COLUMNS:
        browser.js(f"iterationBindingTest.method({json.dumps(method)});document.querySelector('.solver-controls__sample-button').click()")
        calls = browser.js("iterationBindingTest.solves")
        assert browser.js("!document.querySelector('.result-summary__notice').hidden&&document.querySelector('.result-summary__notice').textContent.includes('Sample data')&&!document.querySelector('.iteration-table__notice').hidden&&document.querySelectorAll('.function-graph__legend li').length===0")
        browser.js("document.querySelector('.solver-controls__calculate').click()")
        browser.wait_for("document.querySelector('.result-summary').dataset.status==='success'&&document.querySelector('.result-summary__notice').hidden")
        assert browser.js("iterationBindingTest.solves") == calls + 1
        assert_bound_result(browser, method)
        browser.js("iterationBindingTest.method(document.querySelector('.solver-controls__select').value==='secant'?'newton':'secant')")
        assert browser.js("document.querySelector('.result-summary').dataset.status==='stale'&&document.querySelectorAll('.iteration-table tbody tr').length===0&&document.querySelectorAll('.function-graph__legend li').length===0")
    browser.js("document.querySelector('.solver-controls__reset').click()")
    assert browser.js("document.querySelector('.solver-controls__select').value==='secant'&&document.querySelector('.result-summary').dataset.status==='idle'&&document.querySelector('.result-summary__notice').hidden&&document.querySelector('.iteration-table__notice').hidden&&document.querySelectorAll('.iteration-table tbody tr').length===0&&document.querySelector('.iteration-table__empty h3').textContent==='No iterations yet'")
    print("PASS: Recorded sample provenance, Calculate calls live solver, method switch and reset clear results")


if __name__ == "__main__":
    check_static_assets()
    with Browser() as browser:
        check_presentation_contract(browser)
        check_live_binding(browser)
        assert not browser.errors, browser.errors
    print("PASS: No browser exceptions or unexpected failed requests")
