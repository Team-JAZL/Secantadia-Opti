# Translate one unrounded solver snapshot for the workspace and graph.
from app.services.solver_serialization import serialize_solver_result
from app.services.solver_service import parse_solve_request, solve_with_initial_points


# Validate a request, solve once and serialize its complete calculation snapshot.
def calculate(payload: object) -> dict:
    request = parse_solve_request(payload)
    result, initial_points, computation_time_ms = solve_with_initial_points(request)
    return serialize_solver_result(result, method=request.method, tolerance=request.tolerance,
                                   initial_points=initial_points, computation_time_ms=computation_time_ms)
