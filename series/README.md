# Town Series 3.0 — development preview

ใช้จากโฟลเดอร์หลักของรีโป ระบบนี้แยกจาก make_video.py เดิม ใช้ Python 3.10 ขึ้นไป

## วางแผนแบบออฟไลน์

    python -m series series/episode.txt --plan-only
    python -m series series/episode.txt drafts/one --plan-only
    python -m series next.txt drafts/two --plan-only --previous drafts/one/state.json

ใช้โฟลเดอร์ใหม่เสมอ หากไม่ระบุโฟลเดอร์จะแสดงผลในเทอร์มินัล โหมดปกติสร้างเฉพาะ plan.json กับ state.json โดยไม่ใช้ GPU หรือบริการเสียง ตัวอย่างเป็นบททดสอบสั้น ไม่ใช่เนื้อเรื่องทางการ

เขียนหนึ่งประโยคสั้นต่อบรรทัด ใช้ชื่อผู้พูดตาม cast.json ถ้าไม่ใส่ชื่อจะเป็นนนท์ คำบอกสถานที่ในบทพูดมีผลกับการเลือกฉาก ใส่ scene เองเมื่อพูดถึงสถานที่อื่น ระบบใช้กฎคำสำคัญ ไม่ได้ตีความเรื่องทั้งหมด

    [scene=home take=key mystery=visitor] นนท์: ใครเคาะประตู
    [scene=school pose=cell] มิน: พี่อย่าเปิดนะ
    [scene=home door=close] นนท์: เกือบไปแล้ว

| คำสั่ง | ตัวเลือก |
|---|---|
| scene | home bedroom street school warehouse |
| cut | yes เมื่อเปลี่ยนสถานที่ของคนเดิม |
| camera | auto close wide track |
| pose | run cell shield beckon point reach wave up dead torch sleep |
| face | ชื่อไฟล์ใน assets/generated/faces โดยตัด .png ออก |
| fx | none fog rain flicker |
| sound | knock phone slam |
| door | open close opened closed เฉพาะบ้านและห้องนอน |
| zombie | yes หรือ no |
| take / drop | รหัสของที่เก็บหรือวาง |
| mystery / resolve | รหัสปริศนาที่เปิดหรือเฉลย |

state.json จดจำตัวละครที่ปรากฏ สถานที่ ประตู ของในมือ และปริศนา ระบบตรวจความขัดแย้งตามรหัสเท่านั้น ของในทะเบียนไม่ได้ปรากฏในภาพเอง ใช้ pose=torch หรือ cell เพื่อแสดงพร็อพในมือ

## เพิ่มตัวละครและโมเดล

คัดลอก series/cast.json แล้วใช้ --cast my-cast.json ชื่อ avatar ต้องตรงกับชุด R6 ใน assets/avatars_classic ใส่ height ระหว่าง 0.65 และ 1.3 กับ pitch ระหว่าง 0.6 และ 1.5 ชื่อ voice ใช้กับ Edge เท่านั้น การเปลี่ยน pitch มีผลต่อความเร็วด้วย

ใช้ --sets my-sets.json โดยอ้างโมเดลที่เชื่อถือได้จากโฟลเดอร์หลัก

    {"warehouse":[{"model":"props/radio.glb","xyz":[2,0,-1],"size":1.5,"yaw":0.3,"color":"cc8844"}]}

รองรับพร็อพ flashlight ในตัวและเรขาคณิตนิ่ง OBJ/GLB สีเดียว แกน Y ขึ้น yaw เป็นเรเดียน size คือความยาวด้านใหญ่ที่สุด ยังไม่ส่งต่อวัสดุ กระดูกหรือแอนิเมชันจากไฟล์ต้นฉบับ ตรวจขนาดและตำแหน่งก่อนใช้งาน

## ทดสอบ

    python -m pip install -r series/requirements.txt
    python -m unittest series.test_series

## ส่งออกเมื่อพร้อม

Linux พร้อม EGL OpenGL 3.3, FFmpeg พร้อม libx264, fonts-noto-core และ fonts-dejavu-core ต้องรันจากรากรีโป

    python -m series script.txt output/new --recordings lines
    python -m series script.txt output/other --tts google

ไฟล์เสียงเรียงตามบรรทัดที่มีบท เริ่ม 000.wav ใช้ --tts google หรือ --tts edge เพื่อส่งข้อความไปบริการออนไลน์เฉพาะบรรทัดที่ขาด เสียง Google ใช้เสียงไทยเดียวปรับระดับตามตัวละคร ปากขยับตามความดังสามระดับ ยังไม่แยกหน่วยเสียง ภาพแนวตั้ง 720x1280 ที่ 24 fps หนึ่งผู้พูดต่อช็อตพร้อมซอมบี้เสริม ตรวจ shot-*.jpg และ episode.mp4 ก่อนใช้งานจริง
