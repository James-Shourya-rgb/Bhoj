from playwright.sync_api import sync_playwright
import server, threading,tempfile,cv2
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
 server.DB=tmp+'/test.db'
 http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Web)
 threading.Thread(target=http.serve_forever,daemon=True).start()
 browser=p.chromium.launch(channel='chrome',args=['--no-sandbox'])
 page=browser.new_page()
 page.on('pageerror',lambda e:print(e))
 page.set_default_timeout(4000)
 page.goto('http://127.0.0.1:'+str(http.server_port))
 page.wait_for_selector('#title')
 page.screenshot(full_page=True,path=tmp+'/screen.png')
 from PIL import Image
 assert Image.open(tmp+'/screen.png').width > 0
 click=lambda t:page.get_by_text(t,exact=False).first.click()
 page.wait_for_selector('text=25 min behind schedule')
 click('Edit conditions');page.fill('#stations','5');page.fill('#delay','60');click('Recalculate schedule')
 page.wait_for_selector('text=All batches fit')
 click('Edit conditions');page.fill('#stations','2');page.fill('#delay','0');click('Recalculate schedule')
 page.wait_for_selector('text=25 min behind schedule')
 click('Log ready');assert page.input_value('#qty')=='6'
 page.keyboard.press('Escape')
 click('Update preparation');click('Save update')
 page.wait_for_selector('text=Prepare 46')
 click('Guest check-in');click('View QR')
 page.locator('#qr').screenshot(path=tmp+'/code.png')
 assert cv2.QRCodeDetector().detectAndDecode(cv2.imread(tmp+'/code.png'))[0]=='BHOJ-001'
 page.click('#use');page.wait_for_selector('text=316')
 click('Guest check-in');page.fill('#code','BHOJ-001');click('Redeem pass');page.wait_for_selector('text=Pass already used')
 page.keyboard.press('Escape');click('Simulate 15');page.wait_for_selector('text=7:45 PM')
 page.set_viewport_size({'width':390,'height':844})
 assert page.evaluate('document.documentElement.scrollWidth')<=390
 page.on('dialog',lambda dialog:dialog.accept())
 click('Manage event');page.fill('#ename','Test reception');page.fill('#size','50');click('Start empty event')
 page.wait_for_selector('text=Test reception')
 click('Check in guests');page.fill('#group','12');click('Check in group')
 page.wait_for_selector("text=24% of invited guests");page.reload();page.wait_for_selector('text=24% of invited guests')
 click('Edit plan');page.fill('#v00','25');click('Save plan');page.wait_for_selector('#planForm',state='hidden')
 click('Close event')
 for i in range(4): page.fill('#v'+str(i)+'0','0')
 click('Confirm closure');page.wait_for_selector('text=Event closed')
 browser.close()



