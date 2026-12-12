#!/usr/bin/env python3
"""Verify a history-clean PoP Mobile public-repository *candidate*.

This checks the actual working files and, if present, every reachable Git
commit. It does not approve source-licensing or third-party artwork rights.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    'vendor/freej2me-web/web/libmidi/libmidi.wasm':
        'cfe6a6910c54d5a292b1edf6810f895d588f6c0c2841c7c4c78297097ead1d98',
    'vendor/freej2me-web/web/freej2me-web.jar':
        'de9bc5ef7ef4ace3940f3a45a5441ceac5095f7f6ae181dc2a56c9d6c7be2fd5',
    'vendor/freej2me-web/web/libmedia/transcode/transcode.wasm':
        'a8831d65180feea3ad3a05911c5197a4ce7fd34e0b5d14e5db038ea9c45c0d5b',
}
EMULATOR_JAR = 'vendor/freej2me-web/web/freej2me-web.jar'
MIDI_PATH = 'vendor/freej2me-web/web/libmidi/libmidi.wasm'
# The original Java binary is still approved in historical commits.
HISTORICAL_JAVA_SHA256 = {'d85627e72c97f852f0aae8b7b5e0636ce6198ed02f84259b2efccbf696f5a295', '73b5a7a9e4f26c1581a22867e53fc830f34aff8cd563790c966b103c109fbd15', '75cae16b0bd7c740d214e1a1588ed31801f25edeb44a094ea29d8c9c21830c6b', '6e41225c38306134c45ebbae9f6ebb73caf146a1f27e59e1b9eed352d196ee5d', '5e5e7bc07b995ac6caebed260792891c612a5c3c20cc5562b467cb89c0cac5eb', '409a10c9dece7bcdd08ecd9f59137e739c60901195b467f1ad3c5b3134d827f5', 'eb10f5e2590ca4166e913ca15d85575b181399d53d9664f96b210e3f4eb93240', '806fcc94b778f8928dba15659a3657527890b56affde720d4fa7a7df1783fed0', 'fc32c3a9993952a88996f9ac257e4050b66662d0aabdf5d991a27baae870150c', 'e0ef3f43eaaa24289fd8d1b32b7e7c085a66c3158f623e34c5cfd04c8b48de81', '580741c6490826e28da23921e9bbc16f5447bdd93a7c408066024bfdec479cb9', 'cdd00793081dbef842e9d817a03b141e70c48adbebaba11edbdc68641863606b', '08ffc41af9e1bf815012a03d87e0af0e894eb98181f42b2302a2febf12b343eb', '70d84f5335e16842cdda59249af83e98dfa18c1da713a0a12364715b6f4961ce', EXPECTED[EMULATOR_JAR], '9c291d8d25159181d103c5e3bfc78a74dffe6661378af7601a9141c669528d43', 'ee54975540c927e2978c51dcb47e9828aa5f52a1e0900927a84cc175bfede4a6', 'f25a8e1b768a97c10c5578228d29fd271d41ec60bdacbbd1ac5ef7554915b62a', 'e58d8999c99328bf55f9c1af05d03a1eeec0bd99a193f66ed114698c0855cd29', '7db76f1595018e40942beddfe94b395d05b48b341c4dc2b1b95f945814dcd7e5', 'e05be2358db534de1836212851e9dc6de10b74fa647292793ded94df7c59a53c', '4dcd5c7720dcb9d2b00d82e5d6a991e9383151b699be71afd42c398a66e5a5b9', '1aafed5b1eb09fe7d0dbdcde07ed80b70e2242742b892a3529715d923923907c', 'd00ef039659b3673a6fd5966369f5b470c0a6aebf35ff8dd0052af278f7656bb', '935bd96f62969d51cb4c90d837cb9a766dd40723d79ba5aa336f545bb2154beb', '02abc45c18e64fc3abd351a4f4e2066fb986f8c5c191acf087d9df8c3c7f5b90', 'f14779cf1bf4b4085ecad6fd96759f609591cc154fe3d784644940c5c13b5871', '8d1077f956bbc03892631857d4b79ed04921f272a132140d2ff934a9255614cb', 'b40fd915382f8ec1c19b47f33e7c1e7bf7b2fb365ba32c77f240d2525390ccfd', '3fc06636016f722f5677fbe80f3164c3c77ed9991e7ec40f36be4d5f85c0bc3b', '590eba5d18c0e3567476d3809d8c456b6f3780e61c7ce5def489406e69060a4e', '214a532ea6745461cdaaa11d6a3d7e6a52bc500b0740cbc3057935317aca4cf3', 'da0c58d741cae16f9c8ce592066419a5ece27afa3654696c638cf0e606ddf31c'}


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(['git', '-C', str(ROOT), *args],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=check)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate() -> None:
    problems: list[str] = []
    for rel, wanted in EXPECTED.items():
        path = ROOT / rel
        if not path.is_file():
            problems.append(f'Missing required emulator file: {rel}')
            continue
        actual = digest(path.read_bytes())
        if actual != wanted:
            problems.append(f'Unexpected SHA-256 for {rel}: {actual}')
        else:
            print(f'PASS: {rel} [{actual[:12]}…]')
    midi = ROOT / MIDI_PATH
    if midi.exists():
        contents = midi.read_bytes()
        if b'Roland' in contents or b'ROLAND' in contents.upper():
            problems.append('Old SoundFont identifier present in libmidi.wasm')
        if b'PoP Mobile Original FM GM' not in contents:
            problems.append('Replacement FM SoundFont identifier missing')
    for name in ('PoP JAR Database 2026', '.pop-mobile-local-cache',
                 '.jarchive-cache'):
        if (ROOT / name).exists():
            problems.append(f'Excluded/generated directory present: {name}')
    for path in ROOT.rglob('*.jar'):
        if '_site' in path.relative_to(ROOT).parts[:1] or '.git' in path.relative_to(ROOT).parts:
            continue  # generated Pages deployment and VCS internals are not source files
        if path.relative_to(ROOT).as_posix() != EMULATOR_JAR:
            problems.append(f'Unexpected JAR (possible game file): {path.relative_to(ROOT)}')
    for path in ROOT.rglob('*.sf2'):
        if '_site' in path.relative_to(ROOT).parts[:1] or '.git' in path.relative_to(ROOT).parts:
            continue
        problems.append(f'SoundFont file unexpectedly bundled: {path.relative_to(ROOT)}')
    for path in ROOT.rglob('.git'):
        if '_site' in path.relative_to(ROOT).parts[:1]:
            continue
        if path != ROOT / '.git':
            problems.append(f'Nested Git metadata present: {path.relative_to(ROOT)}')
    if (ROOT / '.gitmodules').exists():
        problems.append('Submodule metadata should not be present')
    if (ROOT / '.git').exists():
        # Normal updates must not make this verifier fail. Audit *every*
        # reachable commit/branch/tag rather than requiring exactly one commit.
        history = git('rev-list', '--all', check=False)
        if history.returncode != 0:
            problems.append('Could not inspect Git history')
        else:
            refs = history.stdout.decode().splitlines()
            print(f'Git history: {len(refs)} reachable commits')
            if not refs:
                problems.append('Git repository has no reachable commit')
            roots = git('rev-list', '--max-parents=0', '--all', check=False)
            if roots.returncode or len(roots.stdout.decode().splitlines()) != 1:
                problems.append('Expected a single independent root history')
            for commit in refs:
                # Check *every* historical copy; deleting a file later does
                # not hide it after making the repository public.
                for rel, wanted in EXPECTED.items():
                    stored = git('show', f'{commit}:{rel}', check=False)
                    approved = HISTORICAL_JAVA_SHA256 if rel == EMULATOR_JAR else {wanted}
                    if stored.returncode or digest(stored.stdout) not in approved:
                        problems.append(f'Unexpected emulator binary in commit {commit[:12]}: {rel}')
                tree = git('ls-tree', '-r', '--name-only', commit, check=False)
                if tree.returncode:
                    problems.append(f'Could not read tree of commit {commit[:12]}')
                    continue
                tracked = tree.stdout.decode().splitlines()
                if any(x.lower().endswith('.jar') and x != EMULATOR_JAR for x in tracked):
                    problems.append(f'A game or unknown JAR was committed: {commit[:12]}')
                if any(x.endswith('.sf2') for x in tracked):
                    problems.append(f'A SoundFont was committed: {commit[:12]}')
                if any(x.startswith('_site/') or x.startswith('PoP JAR Database 2026/') for x in tracked):
                    problems.append(f'Generated site or game database was committed: {commit[:12]}')
            if not problems:
                print('PASS: all reachable commits contain only the approved emulator binaries')
    else:
        print('PASS: no .git directory; exporting a fresh history is possible')
    if problems:
        print('\nNOT SAFE FOR A CLEAN INITIAL PUSH:', file=sys.stderr)
        for item in problems:
            print(' - ' + item, file=sys.stderr)
        raise SystemExit(1)
    print('PASS: public-history snapshot integrity checks')
    print('NOTE: this is NOT approval to publish: verify source access, licensing and gameplay first.')


if __name__ == '__main__':
    validate()
