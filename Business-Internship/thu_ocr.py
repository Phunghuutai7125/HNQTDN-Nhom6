import base64, time
b = base64.b64encode(open('/home/batai/anh.jpg','rb').read()).decode()
print('1. Da doc anh', len(b), flush=True)
rec = env['nhan_su_ai_hoi'].create({'cau_hoi': 'thu ocr'})
print('2. Dang goi Gemini...', flush=True)
t = time.time()
try:
    print('=== KET QUA OCR ===')
    print(rec._ocr_anh(b), flush=True)
except Exception as e:
    print('LOI:', e, flush=True)
print('Mat %.1f giay' % (time.time() - t), flush=True)
env.cr.rollback()

