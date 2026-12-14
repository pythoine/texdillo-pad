"""Data integrity regressions, including genuinely independent processes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from texdillo_pad.command_io import build_command_collection, parse_command_collection, CommandCollectionError
from texdillo_pad.file_io import atomic_write_text, disk_signature, backing_file_status
from texdillo_pad.latex_commands import validate_custom_command, render_template, render_cursor_template, library_categories
from texdillo_pad.preferences import PreferenceStore, PreferenceStoreError, PreferenceLimitError
from texdillo_pad.preference_lock import preference_lock


def custom(key='custom:a', category='Research', template='a'):
    return validate_custom_command(key=key, label='Test', category=category, description='', template=template, languages=['latex'])


class DataIntegrity028(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / 'preferences.json'

    def child(self, code, *args):
        env = os.environ.copy()
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        env['PYTHONPATH'] = str(Path(__file__).resolve().parents[2])
        proc = subprocess.Popen([sys.executable, '-c', code, *map(str,args)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        self.addCleanup(lambda: (proc.kill() if proc.poll() is None else None, proc.communicate()))
        return proc

    def test_independent_process_merges(self):
        script = '''import sys,time
from pathlib import Path
from texdillo_pad.preferences import PreferenceStore
p,gate,key,value,cmd,fav=sys.argv[1:]
s=PreferenceStore(Path(p)); baseline=s.load()
print('ready',flush=True)
while not Path(gate).exists(): time.sleep(.005)
s.update({key:value if key=='source_theme' else value=='true'}, custom_baseline=baseline['custom_commands'], custom_current=[{'key':cmd}], favourites_baseline=baseline['favourite_commands'], favourites_current=[fav])
'''
        gate = self.root/'go'
        a = self.child(script,self.config,gate,'source_theme','dark','custom:a','section')
        b = self.child(script,self.config,gate,'word_wrap','true','custom:b','figure')
        # Use a bounded child timeout even if a worker fails before committing.
        self.assertEqual(a.stdout.readline().strip(),'ready')
        self.assertEqual(b.stdout.readline().strip(),'ready')
        gate.touch()
        for proc in (a,b):
            _,err=proc.communicate(timeout=10)
            self.assertEqual(proc.returncode,0,err)
        state=PreferenceStore(self.config).load()
        self.assertEqual(state['source_theme'],'dark')
        self.assertTrue(state['word_wrap'])
        self.assertEqual({x['key'] for x in state['custom_commands']},{'custom:a','custom:b'})
        self.assertEqual(set(state['favourite_commands']),{'section','figure'})

    def test_lock_timeout_and_process_exit(self):
        lock=self.config.with_suffix('.json.lock')
        proc=self.child('''import sys,time
from pathlib import Path
from texdillo_pad.preference_lock import preference_lock
with preference_lock(Path(sys.argv[1])):
 print('ready',flush=True);time.sleep(30)
''',lock)
        self.assertEqual(proc.stdout.readline().strip(),'ready')
        with self.assertRaises(PreferenceStoreError):
            PreferenceStore(self.config).update({'word_wrap':True})
        proc.kill();proc.communicate(timeout=5)
        self.assertTrue(PreferenceStore(self.config).update({'word_wrap':True})['word_wrap'])

    def test_corrupt_file_not_replaced(self):
        self.config.write_bytes(b'{bad')
        with self.assertRaises(PreferenceStoreError):
            PreferenceStore(self.config).update({'word_wrap':True})
        self.assertEqual(self.config.read_bytes(),b'{bad')

    def test_failed_replace_preserves_old_json(self):
        store=PreferenceStore(self.config);store.update({'source_theme':'dark'})
        old=self.config.read_bytes()
        with patch('texdillo_pad.preferences.os.replace',side_effect=OSError('injected')):
            with self.assertRaises(PreferenceStoreError): store.update({'source_theme':'light'})
        self.assertEqual(self.config.read_bytes(),old)
        self.assertFalse(list(self.root.glob('*.tmp')))

    def test_concurrent_collection_limit(self):
        store=PreferenceStore(self.config)
        store.update({},custom_baseline=[],custom_current=[{'key':f'custom:{i}'} for i in range(200)])
        with self.assertRaises(PreferenceLimitError):
            store.update({},custom_baseline=[],custom_current=[{'key':'custom:extra'}])
        self.assertEqual(len(store.load()['custom_commands']),200)

    def link(self,path,target):
        path.symlink_to(target)

    def test_symlink_chain_and_format(self):
        target=self.root/'actual.tex';target.write_bytes(b'original');target.chmod(0o640)
        intermediate=self.root/'intermediate.tex';self.link(intermediate,'actual.tex')
        link=self.root/'link.tex';self.link(link,intermediate)
        atomic_write_text(link,'é\n','utf-8',b'\xef\xbb\xbf','\r\n')
        self.assertEqual(target.read_bytes(),b'\xef\xbb\xbf\xc3\xa9\r\n')
        self.assertTrue(link.is_symlink() and intermediate.is_symlink())
        if os.name!='nt': self.assertEqual(target.stat().st_mode & 0o777,0o640)

    def test_broken_and_circular_links(self):
        link=self.root/'link.tex';self.link(link,'missing.tex')
        with self.assertRaises(OSError): atomic_write_text(link,'new')
        self.assertTrue(link.is_symlink());self.assertFalse((self.root/'missing.tex').exists())
        link.unlink();self.link(link,'link.tex')
        with self.assertRaises(OSError): atomic_write_text(link,'new')
        self.assertTrue(link.is_symlink())

    def test_same_metadata_retarget_detected(self):
        a=self.root/'a.tex';b=self.root/'b.tex';a.write_text('one');b.write_text('two')
        ns=a.stat().st_mtime_ns;os.utime(b,ns=(ns,ns))
        link=self.root/'link.tex';self.link(link,a);sig=disk_signature(link)
        link.unlink();self.link(link,b)
        self.assertEqual(backing_file_status(link,sig),'changed')

    def test_retarget_after_confirmation_refused(self):
        a=self.root/'a.tex';b=self.root/'b.tex';a.write_text('one');b.write_text('two')
        link=self.root/'link.tex';self.link(link,a);sig=disk_signature(link)
        link.unlink();self.link(link,b)
        with self.assertRaises(OSError): atomic_write_text(link,'changed',expected_signature=sig)
        self.assertEqual(a.read_text(),'one');self.assertEqual(b.read_text(),'two')
        self.assertTrue(link.is_symlink())

    def test_directory_link_refused(self):
        folder=self.root/'folder';folder.mkdir()
        link=self.root/'link.tex';link.symlink_to(folder,target_is_directory=True)
        with self.assertRaises(OSError): atomic_write_text(link,'changed')
        self.assertTrue(link.is_symlink());self.assertTrue(folder.is_dir())

    def test_duplicate_collection_rejected(self):
        payload=build_command_collection([custom()],[])
        record=payload['custom_commands'][0]
        for duplicate in (dict(record),dict(record,label='Other')):
            payload['custom_commands']=[record,duplicate]
            with self.assertRaises(CommandCollectionError): parse_command_collection(json.dumps(payload))

    def test_marker_literal_and_repeat(self):
        text='😀[[cursor]][[selection]]'
        result,caret=render_cursor_template('[[selection]]X[[cursor]][[selection]]',text)
        self.assertEqual(result,text+'X'+text)
        self.assertEqual(caret,len(text)+1)
        self.assertEqual(render_cursor_template('[[selection]]+[[selection]]','abc'),('abc+abc',3))

    def test_legacy_marker_recovery(self):
        with self.assertRaises(ValueError): custom(template='[[cursor]]x[[cursor]]')
        old=validate_custom_command(key='custom:legacy',label='Legacy',category='Custom',description='',template='[[cursor]]x[[cursor]]',languages=['latex'],allow_legacy_markers=True)
        self.assertEqual(old.template,'[[cursor]]x[[cursor]]')
        with self.assertRaises(ValueError): render_template(old,'')
        with self.assertRaises(CommandCollectionError): build_command_collection([old],[])

    def test_casefold_categories_and_reserved(self):
        base=('All','Custom','Favourites','Math')
        self.assertEqual(library_categories(base,[custom(category='math'),custom(category='Research'),custom(category='research'),custom(category='all')]),('All','Custom','Favourites','Math','Research'))
