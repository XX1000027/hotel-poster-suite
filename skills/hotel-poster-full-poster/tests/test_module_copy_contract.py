#!/usr/bin/env python3
import importlib.util, json, os, pathlib, subprocess, sys, unittest

SCRIPT=pathlib.Path(__file__).resolve().parents[1]/'scripts/validate_integrity_contract.py'
spec=importlib.util.spec_from_file_location('integrity_copy_test',SCRIPT); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

class ModuleCopyContractTest(unittest.TestCase):
    def test_required_default_provenance_pass_and_fail_in_both_styles(self):
        sys.path.insert(0,str(SCRIPT.parent))
        import poster_render_validator as render
        cases=[]
        for theme in ('default','oriental'):
            plan={'preflight':{'poster_style':{'id':theme}},'_content_contract':{'notice':{'body':'原文额外退改信息'},'package':{'body':'套餐'}},
                  'integrity_contract':{'module_copy_contract':{'notice':{'source_literals':['原文额外退改信息']},'package':{'source_literals':['套餐']}}}}
            module.bind_required_notice_default(plan)
            contract=plan['integrity_contract']['module_copy_contract']
            sentence=module.required_default_copy('notice',contract['notice'])
            self.assertEqual(contract['notice']['required_default_rules'],[module.NOTICE_DEFAULT_RULE])
            self.assertEqual(contract['notice']['source_literals'],['原文额外退改信息'])
            self.assertEqual(module.required_default_copy('package',contract['notice']),'')
            probe=render.build_probe(plan,{},[])
            probe=probe[probe.index('>')+1:probe.rindex('</script>')]
            for name,copy,owner,passing in (
                ('split-span-pass',sentence.replace('(', '<span>(').replace(')', ')</span>'),'notice',True),
                ('source-extra-pass',sentence+'原文额外退改信息','notice',True),
                ('changed-tail-fail',sentence.replace('底部','顶部'),'notice',False),
                ('partial-tail-fail',sentence[sentence.index('('):],'notice',False),
                ('invented-extra-fail',sentence+'预约后免费取消','notice',False),
                ('other-module-fail',sentence,'package',False),
            ):
                block='<div class="notice-list"><div class="item"><span class="content">'+copy+'</span></div></div>'
                html='<main class="poster"><section data-copy-module="notice">'+(block if owner=='notice' else '原文额外退改信息')+'</section><section data-copy-module="package">'+(block if owner=='package' else '套餐')+'</section></main>'
                with self.subTest(theme=theme,case=name):
                    self.assertEqual(not module.validate_module_copy_contract(contract,html),passing)
                cases.append({'html':html,'probe':probe,'passing':passing,'id':theme+':'+name})
        runtime=pathlib.Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        script=r'''
const c=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await require(c.playwright).chromium.launch({headless:true,executablePath:c.chrome,args:['--no-sandbox']});
try{const p=await b.newPage(),out=[];for(const t of c.cases){await p.setContent(t.html);await p.addScriptTag({content:t.probe});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());out.push({id:t.id,errors:r.errors.filter(e=>e.rule==='FP-CONTENT-PROVENANCE-016')});}console.log(JSON.stringify(out));}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)});
'''
        run=subprocess.run([str(runtime/'bin/node'),'-e',script],input=json.dumps({'cases':cases,'playwright':str(runtime/'node_modules/playwright'),'chrome':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}),text=True,capture_output=True,timeout=60)
        self.assertEqual(run.returncode,0,run.stderr)
        for test,result in zip(cases,json.loads(run.stdout)):
            with self.subTest(browser=test['id']):
                self.assertEqual(not result['errors'],test['passing'],result)
    def test_matching_module_copy_passes(self):
        contract={'package':{'source_literals':['价格：2晚1688元起 房型：5号山中'],'structural_literals':['套餐详情']}}
        html='<section data-copy-module="package"><h2>套餐详情</h2><p>2晚1688元起</p><p>5号山中</p></section>'
        self.assertEqual(module.validate_module_copy_contract(contract,html),[])
    def test_copy_from_other_pdf_module_fails(self):
        contract={'package':{'source_literals':['价格：2晚1688元起 房型：5号山中'],'structural_literals':['套餐详情']},'store':{'source_literals':['泰顺空山隐民宿'],'structural_literals':[]}}
        html='<section data-copy-module="package"><h2>套餐详情</h2><p>泰顺空山隐民宿</p></section><section data-copy-module="store"><p>泰顺空山隐民宿</p></section>'
        errors=module.validate_module_copy_contract(contract,html)
        self.assertTrue(any('package visible copy' in error for error in errors))
    def test_invented_summary_fails(self):
        contract={'package':{'source_literals':['房型：5号山中、1号旧林'],'structural_literals':['套餐详情']}}
        html='<section data-copy-module="package"><h2>套餐详情</h2><p>六房型任选</p></section>'
        self.assertTrue(module.validate_module_copy_contract(contract,html))

class RenderModuleCopyAndSpacingTests(unittest.TestCase):
    def test_scoped_labels_and_padding_cascade_in_both_styles(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import poster_render_validator as render
        runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
        cases = []
        for theme in ('default', 'oriental'):
            plan = {'preflight': {'poster_style': {'id': theme}},
                    '_content_contract': {'hero': {'title': '测试'}},
                    'integrity_contract': {'module_copy_contract': {
                        'hero': {'source_literals': ['测试'], 'structural_literals': ['NO WEEKEND SURCHARGE']},
                        'package': {'source_literals': ['测试'], 'structural_literals': []},
                    }}}
            probe = render.build_probe(plan, {}, [])
            probe = probe[probe.index('>') + 1:probe.rindex('</script>')]
            for name, owner, label, padding, passing in (
                ('registered-label-pass', 'hero', 'NO WEEKEND SURCHARGE', 'padding-left:40px;padding-right:40px', True),
                ('wrong-module-fail', 'package', 'NO WEEKEND SURCHARGE', 'padding-left:40px;padding-right:40px', False),
                ('unregistered-label-fail', 'hero', 'EXTRA BENEFITS', 'padding-left:40px;padding-right:40px', False),
                ('partial-label-fail', 'hero', 'SURCHARGE', 'padding-left:40px;padding-right:40px', False),
                ('padding-reset-fail', 'hero', 'NO WEEKEND SURCHARGE', 'padding:0 40px', False),
            ):
                cases.append({'id': theme + ':' + name, 'probe': probe, 'owner': owner,
                              'label': label, 'padding': padding, 'passing': passing, 'theme': theme})
        script = r'''
const cfg=JSON.parse(require('fs').readFileSync(0,'utf8'));
const {chromium}=require(cfg.playwright);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:cfg.chrome,args:['--no-sandbox']});
 try{
  const page=await browser.newPage(),results=[];
  for(const test of cfg.cases){
   const copy=`<span>${test.label}</span>`;
   await page.setContent(`<style>*{margin:0;box-sizing:border-box}.poster{width:790px}.hero{height:100px}.package-section,.public-section,.rooms-section,.notice-section{padding-top:100px}.package-wrap{${test.padding}}</style>
    <main class="poster" data-style-variant="${test.theme}"><section class="hero" data-copy-module="hero">${test.owner==='hero'?copy:'测试'}</section><section class="package-section package-wrap" data-copy-module="package"><p>${test.owner==='package'?copy:'测试'}</p></section><section class="public-section">测试</section><section class="rooms-section">测试</section><section class="notice-section">测试</section></main>`);
   await page.addScriptTag({content:test.probe});
   const report=JSON.parse(await page.locator('#full-poster-render-report').textContent());
   const measurement=await page.evaluate(()=>{
    const pkg=document.querySelector('.package-section'),s=getComputedStyle(pkg);
    return {gap:pkg.firstElementChild.getBoundingClientRect().top-document.querySelector('.hero').getBoundingClientRect().bottom,left:s.paddingLeft,right:s.paddingRight};
   });
   results.push({id:test.id,measurement,errors:report.errors.filter(e=>e.rule==='FP-CONTENT-PROVENANCE-016'||e.rule==='FP-MODULE-SPACING-012')});
  }
  console.log(JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
'''
        payload = {'cases': cases, 'playwright': str(runtime/'node_modules/playwright'),
                   'chrome': os.environ.get('CHROME_PATH', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')}
        run = subprocess.run([str(runtime/'bin/node'), '-e', script], input=json.dumps(payload),
                             text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        results = json.loads(run.stdout)
        self.assertEqual(len(results), len(cases))
        for test, result in zip(cases, results):
            with self.subTest(case=test['id']):
                self.assertEqual(not result['errors'], test['passing'], result)
                reset = test['id'].endswith('padding-reset-fail')
                self.assertEqual(result['measurement'], {'gap': 0 if reset else 100, 'left': '40px', 'right': '40px'})
                if not test['passing']:
                    expected_rule = 'FP-MODULE-SPACING-012' if reset else 'FP-CONTENT-PROVENANCE-016'
                    self.assertTrue(any(e['rule'] == expected_rule for e in result['errors']), result)


if __name__=='__main__': unittest.main()
