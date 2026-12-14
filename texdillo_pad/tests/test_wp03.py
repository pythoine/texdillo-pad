"""WP03 pure regression and independent-process evidence."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from texdillo_pad.command_io import (CommandCollectionError, parse_command_collection,
    serialize_command_collection, build_command_collection, MAX_COMMAND_COLLECTION_SIZE)
from texdillo_pad.latex_commands import render_cursor_template, validate_custom_command
from texdillo_pad.library_records import (projected_records, projected_favourites, usable_specs,
    invalid_records, committed_collection, spec_from_record)
from texdillo_pad.preferences import PreferenceStore, PreferenceStoreError, PreferenceLimitError


def record(key='custom:a', **kwargs):
    return dict(dict(key=key, label='Example', category='Custom', description='', template='x', languages=['latex']), **kwargs)


def collection(**kwargs):
    return dict(dict(format='texdillopad-command-collection', version=1, custom_commands=[], favourites=[]), **kwargs)


class TemplateBudget(unittest.TestCase):
    def test_expansion_boundary(self):
        with patch('texdillo_pad.latex_commands.MAX_INSERTION_BYTES', 10):
            self.assertEqual(render_cursor_template('[[selection]]'*2, '12345')[0], '1234512345')
            with self.assertRaises(ValueError):
                render_cursor_template('[[selection]]'*2+'a', '12345')

    def test_reject_before_expansion(self):
        with self.assertRaises(ValueError):
            render_cursor_template('[[selection]]'*630, 'x'*100000)

    def test_total_budget_and_unicode(self):
        with patch('texdillo_pad.latex_commands.MAX_INSERTION_BYTES', 10):
            self.assertEqual(render_cursor_template('[[selection]][[cursor]]', '😀', remaining_bytes=6), ('😀', 1))
            with self.assertRaises(ValueError):
                render_cursor_template('[[selection]]', '😀', remaining_bytes=7)

    def test_selection_literal(self):
        text='[[cursor]]é😀'
        self.assertEqual(render_cursor_template('[[selection]][[cursor]][[selection]]', text), (text*2,len(text)))


class StrictCollections(unittest.TestCase):
    def reject(self, **kwargs):
        with self.assertRaises(CommandCollectionError):
            parse_command_collection(json.dumps(collection(**kwargs)))

    def test_metadata_types(self):
        for value in ([], {}, None, False, 3):
            with self.subTest(value=value): self.reject(format=value)
        for value in (True, 1.0, '1', 2, [], {}):
            with self.subTest(value=value): self.reject(version=value)
        self.reject(application=[])

    def test_command_field_types(self):
        for field in ('key','label','category','description','template'):
            with self.subTest(field=field): self.reject(custom_commands=[record(**{field: []})] if field!='key' else [dict(record(),key=[])])
        self.reject(custom_commands=[dict(record(),key=None)])
        self.reject(custom_commands=[dict(record(),key='')])

    def test_invalid_languages(self):
        for value in ('latex', {}, ['latex','unknown'], ['latex',True], []):
            with self.subTest(value=value): self.reject(custom_commands=[record(languages=value)])

    def test_surrogates_all_fields(self):
        for field in ('label','category','description','template','key'):
            with self.subTest(field=field): self.reject(custom_commands=[dict(record(), **{field:'\ud800'})])
        self.reject(application='\udfff')
        self.reject(favourites=['\ud800'])

    def test_bad_favourites(self):
        for value in ([{}],[True],[''],['x'*161],['section']*501):
            with self.subTest(value=value): self.reject(favourites=value)

    def test_nesting_and_duplicate_fields(self):
        for payload in ('['*5000+'0'+']'*5000, '{"format":"texdillopad-command-collection","version":1,"version":1}',
                        '{"format":"texdillopad-command-collection","version":1,"extra":NaN}'):
            with self.assertRaises(CommandCollectionError): parse_command_collection(payload)

    def test_collection_byte_bound(self):
        with self.assertRaises(CommandCollectionError): parse_command_collection(b' '* (MAX_COMMAND_COLLECTION_SIZE+1))
        with patch('texdillo_pad.command_io.MAX_COMMAND_COLLECTION_SIZE', 100):
            with self.assertRaises(CommandCollectionError): serialize_command_collection(collection(custom_commands=[record()]))

    def test_unicode_roundtrip_and_legacy(self):
        c=collection(format='texypad-command-collection',custom_commands=[record(label='日本語é😀',template='e\u0301😀')])
        specs,_=parse_command_collection(serialize_command_collection(c))
        self.assertEqual(specs[0].template,'e\u0301😀')

    def test_serialization_failure_domain(self):
        with self.assertRaises(CommandCollectionError): serialize_command_collection(collection(application='\ud800'))


class Recovery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'prefs.json';self.store=PreferenceStore(self.path)
        self.bad=record('custom:bad',label='');self.good=record('custom:good')

    def seed(self,records,**kwargs):
        self.path.write_text(json.dumps(dict(custom_commands=records,**kwargs)),encoding='utf-8')
        return self.store.committed_snapshot()

    def test_invalid_record_survives_projection_and_save(self):
        state=self.seed([self.bad,self.good]);base=state['custom_commands']
        current=projected_records(base,usable_specs(base))
        self.assertEqual(current,base)
        self.store.update({'source_theme':'dark'},custom_baseline=base,custom_current=current)
        self.assertIn(self.bad,self.store.committed_snapshot()['custom_commands'])

    def test_raw_legacy_and_extra_fields_preserved(self):
        legacy=record('custom:legacy',template='[[cursor]][[cursor]]',extra='raw')
        raw=record('custom:whitespace',label=' Example ',extra='raw')
        base=[legacy,raw]
        self.assertEqual(projected_records(base,usable_specs(base)),base)
        self.assertEqual(len(invalid_records(base)),1)

    def test_explicit_repair_and_removal(self):
        b=self.seed([self.bad,self.good])['custom_commands']
        repaired=record('custom:bad',label='Fixed');s=self.store.update({},custom_baseline=b,custom_current=[repaired,self.good])
        self.assertEqual(len(invalid_records(s['custom_commands'])),0)
        self.store.update({},custom_baseline=s['custom_commands'],custom_current=[self.good])
        self.assertEqual(self.store.committed_snapshot()['custom_commands'],[self.good])

    def test_concurrent_repair_conflict(self):
        b=self.seed([self.bad])['custom_commands'];repaired=record('custom:bad',label='Fixed')
        self.store.update({},custom_baseline=b,custom_current=[repaired])
        with self.assertRaises(PreferenceStoreError):self.store.update({},custom_baseline=b,custom_current=[])
        self.assertEqual(self.store.committed_snapshot()['custom_commands'],[repaired])

    def test_replace_requires_same_snapshot(self):
        b=self.seed([self.bad]);self.store.update({},custom_baseline=b['custom_commands'],custom_current=[self.bad,self.good])
        with self.assertRaises(PreferenceStoreError):self.store.update({},custom_baseline=b['custom_commands'],custom_current=[],favourites_baseline=[],favourites_current=[],require_library_baseline=True)

    def test_invalid_records_count_toward_limit(self):
        raw=[record(f'custom:{i}',label='') for i in range(200)];self.seed(raw)
        with self.assertRaises(PreferenceLimitError):self.store.update({},custom_baseline=raw,custom_current=raw+[self.good])

    def test_ambiguous_records_block_writes(self):
        for records in ([{}],[self.good,self.good],['invalid']):
            self.path.write_text(json.dumps({'custom_commands':records}));old=self.path.read_bytes()
            self.store.load();self.assertTrue(self.store.load_warning)
            with self.assertRaises(PreferenceStoreError):self.store.update({'word_wrap':True})
            self.assertEqual(self.path.read_bytes(),old)

    def test_independent_field_normalization(self):
        self.path.write_text(json.dumps({'view_mode':[], 'source_theme':'dark','live_delay_ms':True,'splitter_sizes':[True,2],'command_library_sidebar_position':{}}))
        state=self.store.load();self.assertEqual(state['source_theme'],'dark');self.assertEqual(state['view_mode'],'split');self.assertEqual(state['live_delay_ms'],850);self.assertEqual(state['splitter_sizes'],[520,520]);self.assertTrue(self.store.load_warning)
        self.store.update({'word_wrap':True});self.assertEqual(self.store.committed_snapshot()['source_theme'],'dark')

    def test_invalid_unicode_is_preserved_but_blocks_export(self):
        bad=record('custom:bad',label='\ud800');self.seed([bad])
        self.store.update({'word_wrap':True});snapshot=self.store.committed_snapshot()
        self.assertEqual(snapshot['custom_commands'],[bad])
        with self.assertRaises(CommandCollectionError):committed_collection(snapshot)

    def test_hidden_favourites_preserved(self):
        self.assertEqual(projected_favourites(['custom:bad','section'], {'figure'}, []), ['custom:bad','figure'])

    def test_fresh_export_independent_process(self):
        initial=self.seed([self.good],favourite_commands=['section'])
        code='''import sys
from pathlib import Path
from texdillo_pad.preferences import PreferenceStore
s=PreferenceStore(Path(sys.argv[1])); b=s.committed_snapshot();r=dict(b['custom_commands'][0],key='custom:new',label='New');s.update({},custom_baseline=b['custom_commands'],custom_current=[r],favourites_baseline=b['favourite_commands'],favourites_current=['figure'])'''
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(Path(__file__).resolve().parents[2]))
        subprocess.run([sys.executable,'-c',code,str(self.path)],env=env,check=True,timeout=10)
        self.assertEqual(initial['custom_commands'],[self.good])
        current=committed_collection(self.store.committed_snapshot());self.assertEqual([x['key'] for x in current['custom_commands']],['custom:new']);self.assertEqual(current['favourites'],['figure'])

    def test_snapshot_lock_failure(self):
        with patch('texdillo_pad.preferences.preference_lock',side_effect=OSError('busy')):
            with self.assertRaises(PreferenceStoreError):self.store.committed_snapshot()
