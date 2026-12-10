# Verify the deployed Flask bundle can render and load assets without a generated public folder.
import fnmatch
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BUNDLE_CHECK = """
import json
from pathlib import Path
from main import app

assert Path(app.root_path).resolve() == Path('app').resolve()
assert not Path('public').exists()
client = app.test_client()
assert client.get('/').status_code == 200
for asset in json.loads(input()):
    response = client.get('/static/' + asset)
    assert response.status_code == 200, (asset, response.status_code)
    if asset.endswith(('.js', '.mjs')):
        assert response.mimetype in ('text/javascript', 'application/javascript'), (asset, response.mimetype)
    if asset.endswith('.css'):
        assert response.mimetype == 'text/css', (asset, response.mimetype)
response = client.post('/api/solve', json={
    'expression': 'x^2-2', 'method': 'secant',
    'parameters': {'x0': 1, 'x1': 2, 'tolerance': 1e-6}
})
assert response.status_code == 200 and response.json['converged']
print('Page, all static assets and solver available without public/.')
"""


# Expand the brace-list glob used for deployment bundle exclusions.
def patterns(value):
    return value[1:-1].split(',') if value.startswith('{') else [value]


class VercelDeploymentTests(unittest.TestCase):
    # Reproduce a fresh Git deployment with only files retained by the function configuration.
    def test_function_bundle_serves_assets_without_cdn_output(self):
        config = json.loads((ROOT / 'vercel.json').read_text(encoding='utf-8'))
        excludes = patterns(config['functions']['main.py']['excludeFiles'])
        assets = [path.relative_to(ROOT / 'app' / 'static').as_posix()
                  for path in (ROOT / 'app' / 'static').rglob('*') if path.is_file()]
        with tempfile.TemporaryDirectory(prefix='secantadia-vercel-') as directory:
            bundle = Path(directory)
            sources = [ROOT / 'main.py', *(ROOT / 'app').rglob('*'), *(ROOT / 'methods').rglob('*')]
            for source in sources:
                relative = source.relative_to(ROOT)
                if not source.is_file() or any(fnmatch.fnmatchcase(relative.as_posix(), pattern) for pattern in excludes):
                    continue
                destination = bundle / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, destination)
            result = subprocess.run([sys.executable, '-c', BUNDLE_CHECK], cwd=bundle,
                                    input=json.dumps(assets), text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
