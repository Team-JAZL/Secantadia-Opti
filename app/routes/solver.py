"""Reserved for HTTP translation; no solver endpoint is registered yet.

When implemented, parse through services.solver_service.parse_solve_request;
return SolverRequestError.reason as a JSON error with HTTP 400. Never pass raw
request parameters or client workload settings into numerical methods.
"""
