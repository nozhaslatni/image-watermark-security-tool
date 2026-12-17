import traceback
try:
    import cv2
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from modules.watermark import WatermarkEngine
    import glob

    engine = WatermarkEngine()

    fichiers = glob.glob("logs_watermarked/*.jpg")
    if not fichiers:
        print("ERREUR : aucune image trouvée dans logs_watermarked/")
    else:
        img_source = fichiers[0]
        print(f"Image utilisée : {img_source}")
        img = cv2.imread(img_source)

        payload = "LOG|2026-04-22T16:42:40|Inconnu|UNKNOWN|0.847|BiometricACS"
        print(f"Payload : {payload}")
        print()

        img_tatouee = engine.embed_lsb_in_image(img.copy(), payload)

        cv2.imwrite("test_lsb_result.png", img_tatouee)
        img_png = cv2.imread("test_lsb_result.png")
        result_png = engine.verify_image_watermark(img_png)

        cv2.imwrite("test_lsb_result_q95.jpg", img_tatouee, [cv2.IMWRITE_JPEG_QUALITY, 95])
        img_jpg = cv2.imread("test_lsb_result_q95.jpg")
        result_jpg = engine.verify_image_watermark(img_jpg)

        print("=" * 40)
        print("RÉSUMÉ")
        print("=" * 40)
        print(f"PNG  : {'OK' if result_png['valid'] else 'FAIL'} — {result_png['details']}")
        print(f"JPEG : {'OK' if result_jpg['valid'] else 'FAIL'} — {result_jpg['details']}")

except Exception:
    traceback.print_exc()

input("\nAppuie sur Entrée pour fermer...")