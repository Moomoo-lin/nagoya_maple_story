# 整合指引

先讀 data/trip.json，再以 purchase_id 關聯商品及退稅。保留原有網站，不覆蓋其他旅遊資料。null 不得補猜；圖片缺失顯示待補，不用錯色示意。官方或零售商圖片可用，但須先放 images/candidates/ 並人工比對品名、規格、顏色與 JAN 相符，才能移入 images/products/；manifest 要記錄來源網址與 status「official_web」。UMBRO 使用咖啡格紋裁圖；深咖啡發熱衣允許標記相近款。比價不計入支出。退款未入帳不得標為已收到。