"""Run from Oppia root. Load just the selector helpers without the web app."""
import ast, json, subprocess, timeit, types, unittest, statistics
from pathlib import Path
source = Path("scripts/check_ci_test_suites_to_run.py")
def load(text):
    tree=ast.parse(text)
    tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {
        'get_test_suites_affected_by_root_file','extend_test_suites_without_duplicates','get_test_suite_by_name_from_list'}]
    mod=types.ModuleType('selector')
    exec('from __future__ import annotations\n'+ast.unparse(tree),vars(mod))
    return mod
old=load(subprocess.check_output(['git','show','3a9940f:'+source.as_posix()]).decode())
new=load(source.read_text())
tests=ast.parse(source.with_name(source.stem+'_test.py').read_text())
test=next(n for n in ast.walk(tests) if isinstance(n,ast.FunctionDef) and n.name.startswith('test_affected_suites_preserve'))
scope={'check_ci_test_suites_to_run':new}
exec(ast.unparse(test),scope)
scope[test.name](unittest.TestCase())
print('PASS: first match, stale mapping, unmapped suite and ordering')
base=Path('core/tests')
suites=json.loads((base/'ci-test-suite-configs/acceptance.json').read_text())['suites']
folder=base/'test-modules-mappings/acceptance'
mapping={p.relative_to(folder).with_suffix('').as_posix():p.read_text().splitlines() for p in sorted(folder.rglob('*.txt'))}
roots=sorted({m for items in mapping.values() for m in items}|{s['module'] for s in suites}|{'unrelated'})
print(len(suites),'suites,',len(mapping),'mappings,',len(roots),'root files incl. control')
def select(mod,root):
    return mod.get_test_suites_affected_by_root_file(root,mapping,suites)
for r in roots:
    assert select(old,r)==select(new,r),r
print('PASS: identical ordered results for every root')
for label,mod in [('Before',old),('After',new)]:
    times=timeit.repeat(lambda:[select(mod,r) for r in roots],repeat=5,number=1)
    print(label,'median of 5 selector passes: %.2f ms'%(statistics.median(times)*1000))
