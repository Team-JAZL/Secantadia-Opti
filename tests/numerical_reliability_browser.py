"""Phase 09: scale-aware warnings and abnormal-stop presentation in Chromium.

Run Flask first, then python tests/numerical_reliability_browser.py.
"""
from browser_smoke import Browser, check_static_assets


def check_reliability_presentation(browser):
    result = browser.js("""(async () => {
      const {createResultSummary}=await import('/static/components/result-summary/result-summary.js');
      const {createCalculationMarkers}=await import('/static/features/workspace/calculation-markers.js');
      const {isSolverResult}=await import('/static/js/api-contracts.js');
      const summary=createResultSummary();document.body.append(summary.element);
      const solve=async(expression,method,tolerance=1e-6,x0=1,x1=2)=>{
        const response=await fetch('/api/solve',{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({expression,method,parameters:{x0,tolerance,...(method==='secant'?{x1}:{})}})});
        const data=await response.json();
        if(!response.ok||!isSolverResult(data,method)) throw new Error('Invalid solver response: '+JSON.stringify(data));
        summary.update({status:'success',result:data});return data;
      };
      const roots=data=>createCalculationMarkers({status:'success',source:'solver',result:data}).filter(m=>m.role==='approximate-root');
      const warning=()=>summary.element.querySelector('.result-summary__warning');
      let loose=true,scaled=true,failures=true,safety=true,contracts=true,unknown=true;
      try {
        for(const method of ['secant','newton']) {
          for(const scale of ['1','1e-20']) {
            const data=await solve(`${scale}*(x^2-2)`,method,1);
            loose&&=data.converged&&data.residualQuality.below_tolerance&&data.residualWarning&&
              !warning().hidden&&warning().textContent.includes('initial function values')&&roots(data).length===0;
          }
          const good=await solve('1e200*(x^2-2)',method);
          scaled&&=good.converged&&!good.residualQuality.below_tolerance&&!good.residualWarning&&warning().hidden&&roots(good).length===1;
          const aborted={...good,converged:false,stopCode:'safety_limit',stoppingReason:'Internal safety policy aborted; convergence was not established.'};
          summary.update({status:'success',result:aborted});
          safety&&=isSolverResult(aborted,method)&&roots(aborted).length===0&&
            summary.element.querySelector('.result-summary__status').textContent==='Did not converge'&&
            createCalculationMarkers({status:'success',result:aborted}).some(m=>m.role==='last-estimate');
          const unavailable={...good,residualQuality:{...good.residualQuality,satisfactory:null},residualWarning:false};
          unknown&&=isSolverResult(unavailable,method)&&roots(unavailable).length===0;
          for(const change of [d=>d.residualQuality.reference_scale=-1,d=>d.residualQuality.relative_residual=-1,
            d=>d.residualQuality.satisfactory='yes',d=>d.residualWarning=true]) {
            const corrupt=structuredClone(good);change(corrupt);contracts&&=!isSolverResult(corrupt,method);
          }
        }
        for(const [expression,method,x0,x1,code] of [
          ['x^2+1','newton',0,1,'zero_derivative'],['x^2+1','secant',-1,1,'zero_denominator'],
          ['x^3-2x+2','newton',0,1,'cycle'],['exp(x)','newton',-1000,1,'invalid_update'],
          ['ln(x)','secant',-1,2,'domain_error'],['1e308*x','newton',10,1,'domain_error']]) {
          const data=await solve(expression,method,1e-6,x0,x1);
          failures&&=!data.converged&&data.stopCode===code&&roots(data).length===0&&
            summary.element.querySelector('.result-summary__status').dataset.converged==='false';
        }
        return {loose,scaled,failures,safety,contracts,unknown};
      } finally {summary.destroy()}
    })()""")
    assert all(result.values()), result
    print("PASS: Scale-aware residual warnings, failure/safety markers, unknown diagnostics and finite response contracts")


if __name__ == "__main__":
    check_static_assets()
    with Browser() as browser:
        check_reliability_presentation(browser)
        assert not browser.errors, browser.errors
    print("PASS: No browser exceptions or unexpected HTTP/asset failures")
