# Hướng dẫn đưa dữ liệu thực tế vào dự án

## Dữ liệu cần chuẩn bị
1. **Ranh giới nghiên cứu:** GeoJSON Polygon/MultiPolygon, EPSG:4326. Có thể xuất từ QGIS (Save Features As → GeoJSON → EPSG:4326). Giữ nguồn, ngày cập nhật, quyền sử dụng. File mẫu ranh giới chỉ là hình mô phỏng, không phải ranh giới Hà Nội.
2. **Mạng lưới đường:** OSM XML đã xuất hợp lệ (.osm), hoặc GeoJSON chỉ có đường giao thông EPSG:4326. XML giữ được ID nút OSM; GeoJSON không có ID nút chỉ sử dụng kết nối tọa độ và mức cao độ xấp xỉ. Không cần thu thập dữ liệu ngoài thực địa để thực hiện QA nội bộ.
3. **Thuộc tính:** giữ highway, oneway, access, vehicle, motor_vehicle, motorcar, maxspeed, layer, bridge, tunnel, junction nếu nguồn có. Không tự thêm thuộc tính mà chưa có bằng chứng. Kiểm tra license và điều kiện ghi công nguồn.
4. **Route cases:** chọn một số cặp điểm dựa trên dữ liệu đã có và ghi chú kỳ vọng liên thông. Không tuyên bố đã kiểm chứng giao thông thực tế nếu chưa đối chiếu nguồn độc lập.

## Quy trình
- Tạo thư mục `data/raw/`, chép `roads.geojson` (hoặc `hanoi.osm`) và `boundary.geojson` vào. Thư mục raw đã nằm trong gitignore để tránh vô tình đăng dữ liệu không phù hợp.
- Trong QGIS kiểm tra CRS, chỉ lấy đường, và nếu cần cắt phạm vi thì xuất một lớp riêng. Sau khi clip có thể làm mất kết nối ở mép khu vực; giữ lớp gốc và ghi rõ giới hạn.
- Chạy lệnh trong README với đúng tên file và thông tin nguồn; ghi ngày lấy dữ liệu và các ngưỡng.
- Mở dashboard HTML; nạp network.geojson và issues.geojson vào QGIS. Kiểm tra từng cảnh báo, phân loại lỗi chắc chắn, nghi vấn và ngoại lệ hợp lệ.
- Xuất báo cáo có số lượng phần tử, chiều dài, issue theo loại, thành phần liên thông, kết quả kiểm tra tuyến kèm giới hạn. Cảnh báo điểm cuối chưa kết nối không tự động kết luận lỗi.
- Chỉ sử dụng dữ liệu và kết quả có quyền công bố khi đưa lên GitHub. Dữ liệu mô phỏng tuyệt đối không tải lên OSM dưới dạng các đường thật.

## Khi ứng tuyển
Mô tả đúng công việc: xây dựng công cụ QA dữ liệu đường giao thông, kiểm tra geometry/topology/attribute, đồ thị có hướng và Dijkstra để kiểm thử khả năng liên thông. Kết quả hiện tại dựa trên fixture mô phỏng; cần chạy thêm dữ liệu OSM thực tế và công bố kết quả kiểm chứng trước khi nói đã đánh giá toàn bộ Hà Nội.
