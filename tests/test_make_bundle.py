import hashlib, io, json, pathlib, runpy, sys, zipfile
from unittest.mock import patch

import pytest

TOOL = pathlib.Path(__file__).resolve().parents[1] / 'tools/make-bundle.py'


def source(data, **extra):
    return {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data), **extra}


def setup(tmp_path, sources):
    launcher = tmp_path / 'launcher'
    plans = launcher / 'assets/plans'
    plans.mkdir(parents=True)
    (plans / 'plan.json').write_text(json.dumps({'sources': sources}))
    release = tmp_path / 'release'
    release.mkdir()
    with zipfile.ZipFile(release / 'bare-prefix-sahin.zip', 'w') as z:
        z.writestr('system.reg', 'prefix')
    downloads = tmp_path / 'downloads'
    args = [str(TOOL), '--launcher', str(launcher), '--release', str(release), '--downloads', str(downloads)]
    return launcher, release, downloads, args


class Response(io.BytesIO):
    def geturl(self):
        return 'https://github.com/release.zip'


def run(args, payload):
    with patch.object(sys, 'argv', args), patch('urllib.request.urlopen', side_effect=lambda url, timeout: Response(payload)) as request:
        runpy.run_path(str(TOOL), run_name='__main__')
    return request


def test_bundles_verified_releases_and_prompts_and_reuses_cache(tmp_path):
    data = b'release zip fixture'
    prompts = b'prompts fixture'
    spec = source(data)
    prompt_spec = source(prompts)
    launcher, release, downloads, args = setup(tmp_path, {
        'asi-loader': spec, 'playstation-prompts': prompt_spec,
        'future': source(b'online', url='https://example.com/online.zip'),
    })
    (release / 'playstation-prompts.zip').write_bytes(prompts)
    request = run(args, data)
    assert request.call_count == 1
    assert request.call_args.kwargs['timeout'] == 60
    assert (downloads / (spec['sha256'] + '.zip')).read_bytes() == data
    bundle = launcher / 'assets/bundle'
    assert (bundle / (spec['sha256'] + '.zip')).read_bytes() == data
    assert (bundle / (spec['sha256'] + '.zip')).stat().st_mode & 0o777 == 0o644
    assert (bundle / (prompt_spec['sha256'] + '.zip')).read_bytes() == prompts
    assert (bundle / 'bare-prefix-sahin.zip').is_file()
    assert run(args, data).call_count == 0


@pytest.mark.parametrize('payload', [b'wrong content', b'far too much content for the pinned file'])
def test_rejects_invalid_download_without_publishing(tmp_path, payload):
    spec = source(b'expected content')
    launcher, _, downloads, args = setup(tmp_path, {'asi-loader': spec})
    with pytest.raises(SystemExit):
        run(args, payload)
    assert list(downloads.iterdir()) == []
    assert not (launcher / 'assets/bundle').exists()


def test_rejects_unknown_source_without_url(tmp_path):
    launcher, _, downloads, args = setup(tmp_path, {'unknown': source(b'unknown')})
    with pytest.raises(SystemExit, match='unrecognized sources'):
        run(args, b'unknown')
    assert not downloads.exists()
    assert not (launcher / 'assets/bundle').exists()


def test_network_failure_cleans_up_temporary_file(tmp_path):
    _, _, downloads, args = setup(tmp_path, {'asi-loader': source(b'expected')})
    with patch.object(sys, 'argv', args), patch('urllib.request.urlopen', side_effect=TimeoutError('timed out')):
        with pytest.raises(SystemExit, match='asi-loader: download failed: timed out'):
            runpy.run_path(str(TOOL), run_name='__main__')
    assert list(downloads.iterdir()) == []
