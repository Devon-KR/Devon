import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from PIL import Image, ImageDraw
import io
from PIL import ImageTk
import random

# ===== 밀리터리 카모플라지 스타일 테마 설정 =====
MILITARY_THEME = {
    'bg_dark': '#2d5016',           # 진한 카모 녹색
    'bg_medium': '#6b5d42',         # 중간 갈색
    'bg_light': '#5a7c3e',          # 밝은 카모 녹색
    'text_primary': '#d4af8f',      # 밝은 베이지/카모색
    'text_secondary': '#c9a961',    # 중간 베이지
    'accent_gold': '#e8d4a8',       # 밝은 카모 베이지
    'accent_orange': '#8b7355',     # 따뜻한 갈색
    'olive_green': '#3d5c26',       # 진한 올리브 녹색
    'border_color': '#4a6b2f',      # 카모 경계선 색
    'fg_text': '#d4af8f'            # 카모 폰트 색상
}

# ===== 카모플라지 패턴 생성 함수 =====
def create_camouflage_pattern(width, height):
    """카모플라지 패턴 생성"""
    # 기본 카모 색상들
    camo_colors = [
        '#2d5016',  # 진한 녹색
        '#3d6b1f',  # 중간 녹색
        '#5a7c3e',  # 밝은 녹색
        '#6b5d42',  # 갈색
        '#8b7355',  # 밝은 갈색
    ]
    
    # 이미지 생성 (RGB)
    img = Image.new('RGB', (width, height), '#2d5016')
    draw = ImageDraw.Draw(img, 'RGBA')
    
    # 큰 불규칙한 형태들 (카모 패턴)
    random.seed(42)  # 일관성 있는 패턴을 위해
    
    for i in range(50):
        x = random.randint(-50, width)
        y = random.randint(-50, height)
        size = random.randint(80, 300)
        color = random.choice(camo_colors)
        alpha = random.randint(100, 180)
        
        # RGB 값으로 변환
        hex_color = color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        draw.ellipse([x, y, x+size, y+size], fill=(r, g, b, alpha))
    
    # 작은 세부 패턴들
    for i in range(100):
        x = random.randint(0, width)
        y = random.randint(0, height)
        size = random.randint(20, 80)
        color = random.choice(camo_colors[2:])
        alpha = random.randint(60, 120)
        
        hex_color = color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        draw.ellipse([x, y, x+size, y+size], fill=(r, g, b, alpha))
    
    return img

def hex_to_rgb(hex_color):
    """16진수 색상을 RGB로 변환"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

# ===== 데이터베이스 관련 함수 =====
class ProductDB:
    def __init__(self, db_name='products.db'):
        self.db_name = db_name
        self.init_db()
    
    def init_db(self):
        """데이터베이스 초기화 및 테이블 생성"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Products (
                productID INTEGER PRIMARY KEY AUTOINCREMENT,
                productName TEXT NOT NULL,
                productPrice INTEGER NOT NULL
            )
        ''')
        conn.commit()
        conn.close()
    
    def insert_product(self, name, price):
        """제품 추가"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO Products (productName, productPrice)
                VALUES (?, ?)
            ''', (name, price))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            messagebox.showerror("오류", f"제품 추가 실패: {str(e)}")
            return False
    
    def get_all_products(self):
        """모든 제품 조회"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM Products')
            products = cursor.fetchall()
            conn.close()
            return products
        except Exception as e:
            messagebox.showerror("오류", f"조회 실패: {str(e)}")
            return []
    
    def search_products(self, keyword):
        """제품명으로 검색"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM Products WHERE productName LIKE ?
            ''', (f'%{keyword}%',))
            products = cursor.fetchall()
            conn.close()
            return products
        except Exception as e:
            messagebox.showerror("오류", f"검색 실패: {str(e)}")
            return []
    
    def update_product(self, product_id, name, price):
        """제품 수정"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE Products SET productName = ?, productPrice = ?
                WHERE productID = ?
            ''', (name, price, product_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            messagebox.showerror("오류", f"제품 수정 실패: {str(e)}")
            return False
    
    def delete_product(self, product_id):
        """제품 삭제"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM Products WHERE productID = ?', (product_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            messagebox.showerror("오류", f"제품 삭제 실패: {str(e)}")
            return False


# ===== GUI 클래스 =====
class ProductManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("제품 관리 시스템 - 밀리터리 카모플라지")
        self.root.geometry("800x600")
        self.root.resizable(False, False)
        
        # 카모플라지 배경 생성
        self.setup_background()
        
        # 스타일 설정
        self.setup_style()
        
        self.db = ProductDB()
        self.selected_product_id = None
        
        self.setup_ui()
        self.refresh_list()
    
    def setup_background(self):
        """카모플라지 배경 설정"""
        # Canvas를 배경으로 사용
        self.canvas = tk.Canvas(self.root, width=800, height=600, 
                               highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        
        # 카모플라지 패턴 생성 및 배경으로 설정
        camo_img = create_camouflage_pattern(800, 600)
        self.camo_photo = ImageTk.PhotoImage(camo_img)
        self.canvas.create_image(0, 0, image=self.camo_photo, anchor="nw")
    
    def setup_style(self):
        """밀리터리 스타일 테마 설정"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Frame 스타일
        style.configure('TFrame',
                       background=MILITARY_THEME['bg_dark'])
        
        # LabelFrame 스타일
        style.configure('TLabelframe', 
                       background=MILITARY_THEME['bg_dark'],
                       foreground=MILITARY_THEME['text_primary'],
                       borderwidth=2)
        style.configure('TLabelframe.Label',
                       background=MILITARY_THEME['bg_dark'],
                       foreground=MILITARY_THEME['accent_gold'],
                       font=('Consolas', 10, 'bold'))
        
        # Label 스타일
        style.configure('TLabel',
                       background=MILITARY_THEME['bg_dark'],
                       foreground=MILITARY_THEME['text_primary'],
                       font=('Consolas', 9))
        
        # Entry 스타일
        style.configure('TEntry',
                       fieldbackground=MILITARY_THEME['bg_medium'],
                       foreground=MILITARY_THEME['fg_text'],
                       font=('Consolas', 9))
        
        # Button 스타일
        style.configure('TButton',
                       background=MILITARY_THEME['olive_green'],
                       foreground=MILITARY_THEME['accent_gold'],
                       font=('Consolas', 9, 'bold'),
                       borderwidth=2)
        style.map('TButton',
                 background=[('active', MILITARY_THEME['accent_orange']),
                            ('pressed', MILITARY_THEME['bg_medium'])])
        
        # Treeview 스타일
        style.configure('Treeview',
                       background=MILITARY_THEME['bg_medium'],
                       foreground=MILITARY_THEME['text_primary'],
                       fieldbackground=MILITARY_THEME['bg_medium'],
                       font=('Consolas', 9),
                       rowheight=25,
                       borderwidth=2)
        style.configure('Treeview.Heading',
                       background=MILITARY_THEME['olive_green'],
                       foreground=MILITARY_THEME['accent_gold'],
                       font=('Consolas', 9, 'bold'),
                       borderwidth=2)
        style.map('Treeview',
                 background=[('selected', MILITARY_THEME['accent_orange'])],
                 foreground=[('selected', MILITARY_THEME['bg_dark'])])
        
        # Scrollbar 스타일
        style.configure('Vertical.TScrollbar',
                       background=MILITARY_THEME['bg_light'],
                       troughcolor=MILITARY_THEME['bg_medium'],
                       bordercolor=MILITARY_THEME['border_color'],
                       arrowcolor=MILITARY_THEME['accent_gold'])
    
    
    def setup_ui(self):
        """UI 설정"""
        # 상단 프레임 - 입력 부분
        input_frame = ttk.LabelFrame(self.canvas, text="제품 정보 입력", padding=10)
        self.canvas.create_window(400, 40, window=input_frame, anchor="n", width=780)
        
        # 제품명 입력
        ttk.Label(input_frame, text="제품명:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.name_entry = ttk.Entry(input_frame, width=30)
        self.name_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        # 가격 입력
        ttk.Label(input_frame, text="가격:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.price_entry = ttk.Entry(input_frame, width=30)
        self.price_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        
        # 검색 입력
        ttk.Label(input_frame, text="검색:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.search_entry = ttk.Entry(input_frame, width=30)
        self.search_entry.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        
        input_frame.columnconfigure(1, weight=1)
        
        # 버튼 프레임 - 첫 번째 행
        button_frame1 = ttk.Frame(self.canvas)
        self.canvas.create_window(400, 125, window=button_frame1, anchor="n", width=780)
        button_frame1.configure(style='TFrame')
        
        ttk.Button(button_frame1, text="추가", command=self.add_product).pack(side="left", padx=3)
        ttk.Button(button_frame1, text="수정", command=self.update_product).pack(side="left", padx=3)
        ttk.Button(button_frame1, text="삭제", command=self.delete_product).pack(side="left", padx=3)
        ttk.Button(button_frame1, text="검색", command=self.search_product).pack(side="left", padx=3)
        ttk.Button(button_frame1, text="전체 조회", command=self.refresh_list).pack(side="left", padx=3)
        
        # 버튼 프레임 - 두 번째 행
        button_frame2 = ttk.Frame(self.canvas)
        self.canvas.create_window(400, 155, window=button_frame2, anchor="n", width=780)
        button_frame2.configure(style='TFrame')
        
        ttk.Button(button_frame2, text="엑셀로 저장", command=self.export_to_excel).pack(side="left", padx=3)
        
        # 데이터 목록 표시
        list_frame = ttk.LabelFrame(self.canvas, text="제품 목록 (더블클릭으로 수정/삭제)", padding=10)
        self.canvas.create_window(400, 350, window=list_frame, anchor="center", width=780, height=420)
        
        # Treeview 설정
        self.tree = ttk.Treeview(list_frame, columns=("ID", "이름", "가격"), height=15, show="headings")
        self.tree.heading("#0", text="")
        self.tree.heading("ID", text="ID")
        self.tree.heading("이름", text="제품명")
        self.tree.heading("가격", text="가격")
        
        self.tree.column("#0", width=0, stretch=False)
        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("이름", width=400, anchor="w")
        self.tree.column("가격", width=100, anchor="center")
        
        # 스크롤바
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(fill="both", expand=True, side="left")
        scrollbar.pack(side="right", fill="y")
        
        # Treeview 더블클릭 이벤트 (수정/삭제용)
        self.tree.bind("<Double-Button-1>", self.on_tree_double_click)
    
    def on_tree_double_click(self, event):
        """Treeview 더블클릭 이벤트 - 수정/삭제용"""
        selection = self.tree.selection()
        if selection:
            item = selection[0]
            values = self.tree.item(item, "values")
            self.selected_product_id = int(values[0])
            self.name_entry.delete(0, tk.END)
            self.name_entry.insert(0, values[1])
            self.price_entry.delete(0, tk.END)
            self.price_entry.insert(0, values[2])
            messagebox.showinfo("정보", "데이터가 상단으로 로드되었습니다.\n수정 또는 삭제하세요.")
    
    
    def add_product(self):
        """제품 추가"""
        name = self.name_entry.get().strip()
        price_str = self.price_entry.get().strip()
        
        if not name:
            messagebox.showwarning("경고", "제품명을 입력하세요.")
            return
        
        try:
            price = int(price_str)
            if price < 0:
                raise ValueError("가격은 0 이상이어야 합니다.")
        except ValueError:
            messagebox.showwarning("경고", "유효한 가격을 입력하세요.")
            return
        
        if self.db.insert_product(name, price):
            messagebox.showinfo("성공", "제품이 추가되었습니다.")
            self.name_entry.delete(0, tk.END)
            self.price_entry.delete(0, tk.END)
            self.search_entry.delete(0, tk.END)
            self.selected_product_id = None
            self.refresh_list()
    
    def update_product(self):
        """제품 수정"""
        if self.selected_product_id is None:
            messagebox.showwarning("경고", "수정할 제품을 선택하세요.")
            return
        
        name = self.name_entry.get().strip()
        price_str = self.price_entry.get().strip()
        
        if not name:
            messagebox.showwarning("경고", "제품명을 입력하세요.")
            return
        
        try:
            price = int(price_str)
            if price < 0:
                raise ValueError("가격은 0 이상이어야 합니다.")
        except ValueError:
            messagebox.showwarning("경고", "유효한 가격을 입력하세요.")
            return
        
        if self.db.update_product(self.selected_product_id, name, price):
            messagebox.showinfo("성공", "제품이 수정되었습니다.")
            self.name_entry.delete(0, tk.END)
            self.price_entry.delete(0, tk.END)
            self.search_entry.delete(0, tk.END)
            self.selected_product_id = None
            self.refresh_list()
    
    def delete_product(self):
        """제품 삭제"""
        if self.selected_product_id is None:
            messagebox.showwarning("경고", "삭제할 제품을 선택하세요.")
            return
        
        if messagebox.askyesno("확인", "정말로 삭제하시겠습니까?"):
            if self.db.delete_product(self.selected_product_id):
                messagebox.showinfo("성공", "제품이 삭제되었습니다.")
                self.name_entry.delete(0, tk.END)
                self.price_entry.delete(0, tk.END)
                self.search_entry.delete(0, tk.END)
                self.selected_product_id = None
                self.refresh_list()
    
    def search_product(self):
        """제품 검색"""
        keyword = self.search_entry.get().strip()
        
        if not keyword:
            messagebox.showwarning("경고", "검색어를 입력하세요.")
            return
        
        products = self.db.search_products(keyword)
        self.display_products(products)
    
    def refresh_list(self):
        """전체 제품 목록 새로고침"""
        products = self.db.get_all_products()
        self.display_products(products)
        self.name_entry.delete(0, tk.END)
        self.price_entry.delete(0, tk.END)
        self.search_entry.delete(0, tk.END)
        self.selected_product_id = None
    
    def display_products(self, products):
        """제품 목록 표시"""
        # 기존 항목 삭제
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 새로운 항목 추가
        for product in products:
            self.tree.insert("", "end", values=(product[0], product[1], product[2]))
    
    def export_to_excel(self):
        """엑셀 파일로 저장"""
        products = self.db.get_all_products()
        
        if not products:
            messagebox.showwarning("경고", "저장할 데이터가 없습니다.")
            return
        
        # 저장할 파일 경로 선택
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
            initialfile=f"products_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
        
        if not file_path:
            return
        
        try:
            # 워크북 생성
            wb = Workbook()
            ws = wb.active
            ws.title = "Products"
            
            # 헤더 설정
            headers = ["제품ID", "제품명", "가격"]
            ws.append(headers)
            
            # 헤더 스타일
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF")
            
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # 데이터 추가
            for product in products:
                ws.append(product)
            
            # 열 너비 조정
            ws.column_dimensions['A'].width = 15
            ws.column_dimensions['B'].width = 30
            ws.column_dimensions['C'].width = 15
            
            # 데이터 셀 정렬
            for row in ws.iter_rows(min_row=2, max_row=len(products) + 1):
                for idx, cell in enumerate(row):
                    if idx == 2:  # 가격 열
                        cell.alignment = Alignment(horizontal="center")
                    else:
                        cell.alignment = Alignment(horizontal="left")
            
            wb.save(file_path)
            messagebox.showinfo("성공", f"엑셀 파일이 저장되었습니다.\n{file_path}")
        
        except Exception as e:
            messagebox.showerror("오류", f"파일 저장 실패: {str(e)}")


# ===== 메인 실행 =====
if __name__ == "__main__":
    root = tk.Tk()
    app = ProductManagerApp(root)
    root.mainloop()
