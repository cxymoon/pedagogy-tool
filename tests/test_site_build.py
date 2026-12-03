from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.parse import unquote, urlsplit
import zipfile

ROOT=Path(__file__).resolve().parents[1]
class LocalLinks(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ('script','img','link'):self.links.append(attrs.get('src') or attrs.get('href'))
        elif tag=='a':self.links.append(attrs.get('href'))
class SiteBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable,str(ROOT/'scripts/build_site.py')],check=True,capture_output=True)
    def test_home_demo_docs_have_resolvable_local_links(self):
        for name in ['index.html','demo.html','live.html','docs.html']:
            page=ROOT/'dist'/name;parser=LocalLinks();parser.feed(page.read_text())
            for link in parser.links:
                if not link or link.startswith(('#','data:')):continue
                url=urlsplit(link)
                if url.scheme or url.netloc:continue
                self.assertTrue((page.parent/unquote(url.path)).exists(),(name,link))
    def test_source_download_contains_the_runnable_repository(self):
        archive=ROOT/'dist/assets/downloads/pedagogy-tool-source.zip'
        with zipfile.ZipFile(archive) as z:
            names=set(z.namelist())
            for relative in ['web/index.html','web/demo.html','pedagogy_tool/cli.py','configs/edumcts.json',
                             'docker/Dockerfile','docs/development.md','Makefile','README.zh-CN.md','.env.example']:
                self.assertIn('pedagogy-tool/'+relative,names)
            self.assertFalse(any('/.venv/' in n or '/dist/' in n or '/__pycache__/' in n for n in names))
            self.assertFalse(any(Path(n).name.startswith('.env') and Path(n).name!='.env.example' for n in names))
    def test_paper_and_diagrams_are_bundled(self):
        self.assertTrue((ROOT/'dist/assets/papers/edumcts.pdf').read_bytes().startswith(b'%PDF'))
        for method in ['master','edumcts']:
            for language in ['zh','en']:
                self.assertIn('<svg',(ROOT/f'dist/assets/images/{method}-flow-{language}.svg').read_text())
        self.assertEqual(json.loads((ROOT/'site-content/landing.json').read_text())['version'],'0.6.0')

    def test_showcase_pairs_match_saved_teaching_path(self):
        records=json.loads((ROOT/'examples/curated.json').read_text())
        cases=json.loads((ROOT/'site-content/showcase.json').read_text())['cases']
        for record in records:
            if record['id'] not in cases:continue
            annotations=cases[record['id']]['rounds']
            teachers=[i for i,t in enumerate(record['turns']) if t['role'].startswith('teacher_')]
            self.assertEqual(len(teachers),len(annotations))
            nodes={n['node_id']:n for n in record['tree']};path='root'
            for i,annotation in zip(teachers,annotations):
                self.assertEqual(record['turns'][i+1]['role'],'student')
                path+='/'+record['turns'][i]['role'].removeprefix('teacher_')
                node=nodes[path]
                self.assertEqual([t['content'] for t in node['history']], [t['content'] for t in record['turns'][:i+2]])
                self.assertIn(node['transition_eval']['progress'],[-2,-1,0,1,2])
                self.assertTrue(annotation['title']['zh'] and annotation['title']['en'])

    def test_browser_scripts_and_styles_have_cache_versions(self):
        for page in (ROOT/'dist').glob('*.html'):
            parser=LocalLinks();parser.feed(page.read_text())
            for link in parser.links:
                if link and urlsplit(link).path.endswith(('.js','.css')):
                    self.assertIn('v=',urlsplit(link).query,(page.name,link))
