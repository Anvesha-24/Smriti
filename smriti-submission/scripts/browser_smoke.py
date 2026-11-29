"""Real Chromium UI test using the text recovery input, not live microphone ASR.
Run against an already started application; uses isolated browser sessions.
"""
import argparse, pathlib, os
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser()
parser.add_argument('--url',default='http://127.0.0.1:3000')
parser.add_argument('--screens',default='')
parser.add_argument('--chromium',default=os.environ.get('CHROMIUM_PATH'))
args=parser.parse_args()
shots=pathlib.Path(args.screens) if args.screens else None
if shots: shots.mkdir(parents=True,exist_ok=True)
def shot(page,number):
    if shots: page.screenshot(path=str(shots/f'{number:02d}.png'),animations='disabled')
def send(page,text):
    page.locator('#text').fill(text)
    page.locator('#send').click()
def response(page,text): expect(page.locator('#response')).to_contain_text(text,timeout=10000)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=args.chromium,args=['--no-sandbox','--disable-dev-shm-usage'])
    a=browser.new_context(viewport={'width':1100,'height':1000},device_scale_factor=1)
    b=browser.new_context(viewport={'width':1100,'height':1000},device_scale_factor=1)
    patient=a.new_page(); caregiver=b.new_page()
    errors=[]
    for page in [patient,caregiver]:
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(args.url)
    expect(patient.locator('h1').first).to_contain_text("When you forget")
    shot(patient,1)
    patient.locator('#name').fill('Sunita');patient.locator('#create').click()
    expect(patient.locator('#greeting')).to_have_text('Hello, Sunita')
    expect(patient.locator('#inviteCode')).to_contain_text('Share this one-time code:')
    code=patient.locator('#inviteCode').inner_text().split(': ',1)[1]
    caregiver.locator('#name').fill('Priya');caregiver.locator('#inviteInput').fill(code);caregiver.locator('#join').click()
    expect(caregiver.locator('#greeting')).to_have_text('Hello, Priya')
    send(patient,'Where is my bank wali book?');response(patient,'Are you asking about your passbook?');shot(patient,2)
    send(patient,'Yes');response(patient,'no saved information');shot(patient,3)
    send(patient,'Yes');response(patient,'can now see your request');shot(patient,4)
    expect(caregiver.locator('#requests')).to_contain_text('passbook',timeout=12000)
    caregiver.get_by_role('button',name='Answer by voice').click();send(caregiver,'I kept it in the second drawer of the cupboard.');response(caregiver,'Share this answer');shot(caregiver,5)
    send(caregiver,'Yes');response(caregiver,'saved and shared');shot(caregiver,6)
    expect(patient.locator('#requests')).to_contain_text('Answered by Priya',timeout=12000)
    send(patient,'Where is my passbook?');response(patient,'Priya last reported');response(patient,'second drawer');shot(patient,7)
    send(patient,'I kept my keys in the bedroom.');response(patient,'Save this memory');send(patient,'Yes');response(patient,'Memory saved')
    send(patient,'I moved my keys into the kitchen.');response(patient,'Save this memory');send(patient,'Yes');response(patient,'Memory saved')
    send(patient,'Where are my keys?');response(patient,'kitchen')
    send(patient,'Where were they before that?');response(patient,'bedroom');shot(patient,8)
    send(patient,'I went to the park today.');response(patient,'Save this memory');send(patient,'Yes');response(patient,'Memory saved')
    send(patient,'What did I do today?');response(patient,'park');shot(patient,9)
    patient.reload();expect(patient.locator('#greeting')).to_have_text('Hello, Sunita');send(patient,'Where is my passbook?');response(patient,'second drawer')
    assert not errors, errors
    print('PASS: real Chromium, separate patient/caregiver contexts, ambiguity clarification, consent, request delivery, caregiver confirmation, attributed recall, historical follow-up, diary and page reload. No page errors. Text recovery input used; microphone and TTS audio not verified.')
    browser.close()
