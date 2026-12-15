#!/usr/bin/env python3
"""Publish the validated stage to offline/ and mirror its files to the Pages root."""
import json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'.clone-work/stage'
def main():
 subprocess.run(['node',str(ROOT/'scripts/verify-local-page.mjs'),str(STAGE)],check=True)
 manifest=json.loads((STAGE/'manifest.json').read_text())
 assert not manifest['failures'],manifest['failures']
 offline=ROOT/'offline';backup=ROOT/'.clone-work/previous-offline'
 if backup.exists():shutil.rmtree(backup)
 if offline.exists():offline.rename(backup)
 shutil.copytree(STAGE,offline)
 for p in STAGE.rglob('*'):
  if p.is_file() and p.name!='README.md':
   target=ROOT/p.relative_to(STAGE);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
 print('Saved offline/ and mirrored',len(list(STAGE.rglob('*'))),'paths to the Pages root.')
if __name__=='__main__':main()
