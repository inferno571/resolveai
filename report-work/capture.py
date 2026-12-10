from pathlib import Path
import subprocess, tempfile, os, base64
w=Path(__file__).resolve().parent
root=w.parent
js=next((root/'frontend/dist/assets').glob('*.js')).read_text(encoding='utf8')
css=next((root/'frontend/dist/assets').glob('*.css')).read_text(encoding='utf8')
logo='data:image/svg+xml;base64,'+base64.b64encode((root/'frontend/public/favicon.svg').read_bytes()).decode()
js=js.replace('/favicon.svg',logo)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
    tmp=Path(td)
    f=tmp/'view.html'
    f.write_text('<meta charset="utf-8"><style>'+css+'</style><div id="root"></div><script>window.fetch=async()=>new Response(JSON.stringify({documents:[],model_available:false}));</script><script type="module">const location={hostname:"127.0.0.1",hash:"#desktop='+'x'*40+'"};'+js.replace('</script','<\\/script')+'</script>',encoding='utf8')
    edge=Path(os.environ['ProgramFiles'])/'Google/Chrome/Application/chrome.exe'
    run=subprocess.run([str(edge),'--headless=new','--disable-gpu','--disable-crash-reporter','--no-sandbox','--hide-scrollbars','--disable-background-networking','--no-first-run','--user-data-dir='+str(tmp/'profile'),'--virtual-time-budget=2000','--window-size=1200,830','--screenshot='+str(tmp/'interface.png'),f.as_uri()],capture_output=True,timeout=25,creationflags=subprocess.CREATE_NO_WINDOW)
    print(run.returncode,run.stderr.decode('utf8','replace')[-420:])
    import shutil
    shutil.copy2(tmp/'interface.png',w/'interface.png')
    assert (w/'interface.png').stat().st_size>15000
