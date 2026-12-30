# Bonsai Studio

Ứng dụng desktop Python để tách thân bonsai từ ảnh phôi và xuất PNG trong suốt.

## Cài đặt

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Chạy

```powershell
.\.venv\Scripts\python.exe main.py
```

## Quy trình

1. Chọn ảnh phôi.
2. Chọn **Tách thân chính** để mở trình tô mặt nạ. Tô thân chính bằng cọ tròn
   **Giữ thân**; vòng tròn xem trước hiển thị cỡ cọ. Chỉnh đường kính cọ theo
   pixel ảnh, dùng **+ Zoom / − Zoom**, **Vừa khung** và thanh cuộn để thao tác
   chính xác. Dùng **Sửa vùng đã tô** để xóa nét tô hoặc **Làm lại** để xóa toàn
   bộ mặt nạ, sau đó chọn **Tách phôi** để tạo ảnh tách thân.
3. Xem trước ảnh tách thân (nền trắng) và chọn **Lưu** để xuất file PNG.

Ảnh tách thân giữ nguyên màu ảnh gốc, giữ nguyên kích thước ảnh và dùng alpha
trong suốt cho vùng không được tô. Ứng dụng chỉ xử lý cục bộ, không gọi dịch vụ
bên ngoài.
