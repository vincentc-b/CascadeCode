import csv, hashlib, json, pathlib, subprocess
root=pathlib.Path.cwd()
def git(*args): return subprocess.check_output(['git','--no-replace-objects',*args])
def rev(ref): return git('rev-parse',ref).decode().strip()
def sha(blob): return hashlib.sha256(blob).hexdigest()
base=root/'docs/feature_artifacts/feat_067_004'
rows=list(csv.DictReader((base/'reconstruction-repair/provenance.tsv').open(),delimiter='\t'))
for row in rows:
    revision=row['revision']; path=row['repository_path']; spec=revision+':'+path
    assert rev(revision+'^{commit}')==revision
    assert rev(spec)==row['git_blob']
    assert sha(git('cat-file','blob',spec))==row['actual_sha256']
    if row['declared_sha256'] and row['declared_sha256']!='-':
        assert (row['actual_sha256']==row['declared_sha256'])== (row['result']=='match'),row
ancestry=['4b68511d','de7da6d13eaf8626f064c46c4b0dd915876e3c36','f7cef9cba2c94bcdebf4d3b561479ff4e6fa86d4','4fe639238d0febc299e5d7d0a57e1ee875b5fc88','e967ccbc1','09a4dc787','f862f6870','695106471','762972a1c','fbacc809b','181b4d0ef']
for ref in ancestry:
    subprocess.run(['git','merge-base','--is-ancestor',ref,'HEAD'],check=True)
changes={}
for commit in ('09a4dc787','762972a1c'):
    files=git('diff-tree','--no-commit-id','--name-only','-r',commit).decode().splitlines()
    for path in files:
        assert rev(commit+':'+path)==rev('HEAD:'+path),path
        assert sha((root/path).read_bytes())==sha(git('cat-file','blob','HEAD:'+path))
    changes[rev(commit)]=files
for prefix in ('cascade','architecture','PRODUCT.md','DESIGN.md','README.md','skills','docs/feature_artifacts/feat_067_004/independent','docs/feature_artifacts/feat_067_004/keyboard-lens-verification'):
    assert not git('diff','--name-only','4b68511d','HEAD','--',prefix)
record={'candidate':rev('HEAD'),'ancestry':[rev(ref) for ref in ancestry],'verified_provenance_rows':len(rows),'lineage_mismatches':[row for row in rows if row['result'].startswith('differs')],'byte_matched_changes':changes,'responsive_blob':rev('HEAD:tests/war_room/test_responsive_layout.py')}
print(json.dumps(record,indent=2))
