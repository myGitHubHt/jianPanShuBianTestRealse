import socket
import threading
import json
import tkinter as tk
from tkinter import messagebox

class StudentClient:
    """学生选择系统客户端类"""

    def __init__(self, host='192.168.60.211', port=9999):
        """
        初始化客户端
        :param host: 服务端地址，默认为本地回环地址
        :param port: 服务端端口，默认为9999
        """
        self.host = host
        self.port = port
        self.port2 = 9998
        self.client_socket = None
        self.students = []  # 学生列表
        self.chosen = set()  # 已选择的学生集合
        self.buttons = {}  # 学生按钮字典，用于批量更新状态
        self.root = None
        self.data_received = False  # 标记是否已接收数据
        self.running = True  # 标记客户端是否运行中
        self.wanJiaName = ''
        self.chosen_students_window = None  # 管理选中学生窗口引用

        # 连接服务端
        self.connect()

        # 等待数据接收完成后创建GUI
        import time
        while not self.data_received and self.running:
            time.sleep(0.1)

        # 在主线程中创建GUI界面
        if self.running:
            self.create_gui()

    def connect(self):
        """连接服务端并启动接收线程"""
        try:
            # 创建TCP套接字
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # 连接到服务端
            self.client_socket.connect((self.host, self.port))
            print('连接服务器成功')

            # 启动接收消息的线程
            recv_thread = threading.Thread(target=self.receive_messages)
            recv_thread.daemon = True  # 设置为守护线程
            recv_thread.start()
        except Exception as e:
            print(f'连接服务器失败: {e}')
            messagebox.showerror('错误', f'连接服务器失败: {e}')
            self.running = False

    def receive_messages(self):
        """接收服务端消息的线程函数"""
        buffer = b''  # 数据缓冲区

        while self.running:
            try:
                # 接收数据
                data = self.client_socket.recv(4096)
                if not data:
                    # 服务端断开连接
                    print('服务端已关闭连接')
                    self.running = False
                    # 如果GUI已创建，在主线程中显示消息
                    if self.root:
                        self.root.after(0, lambda: messagebox.showinfo('提示', '服务端已关闭，程序将退出'))
                        self.root.after(100, self.on_close)
                    break

                # 将数据添加到缓冲区
                buffer += data

                # 尝试解析JSON
                try:
                    message_str = buffer.decode('utf-8')
                    message = json.loads(message_str)
                    print(f'解析消息: {message}')

                    # 根据消息类型处理
                    if message['type'] == 'student_list':
                        # 收到学生列表
                        self.students = message['students']
                        self.chosen = set(message['chosen'])
                        print(f'收到学生列表: {len(self.students)} 个学生')
                        self.data_received = True

                    elif message['type'] == 'status_update':
                        # 收到状态更新
                        self.chosen = set(message['chosen'])
                        self.update_buttons()

                    elif message['type'] == 'select_success':
                        # 选择成功
                        student = message['student']
                        messagebox.showinfo('成功', f'成功选择: {student}')
                        self.wanJiaName = student
                        import pickle
                        import os
                        # 获取服务器连接信息
                        server_address = self.client_socket.getpeername()
                        server_ip = server_address[0]
                        server_port = server_address[1]
                        # 保存学生名称和服务器连接信息到临时文件
                        with open('student_info.pkl', 'wb') as f:
                            pickle.dump({
                                'name': self.wanJiaName,
                                'server_ip': server_ip,
                                'server_port': self.port2
                            }, f)
                            # 启动mouseMoveEatFood141.py（使用非阻塞方式）
                        import subprocess
                        subprocess.Popen(['python', 'mouseMoveEatFood14.py'])
                        # 先设置running为False，让接收线程退出
                        self.running = False
                        
                        # 等待一小段时间让线程退出
                        import time
                        time.sleep(0.2)
                        
                        # 然后关闭套接字
                        self.client_socket.close()
                        
                        # 关闭GUI
                        if self.root:
                            self.root.after(100, self.on_close)

                    elif message['type'] == 'select_failed':
                        # 选择失败
                        student = message['student']
                        reason = message['reason']
                        messagebox.showwarning('失败', f'选择失败: {reason}')

                    elif message['type'] == 'admin_grades':
                        # 收到班级列表
                        grades = message['grades']
                        if hasattr(self, 'admin_window') and self.admin_window.winfo_exists():
                            self.admin_window.after(0, lambda g=grades: self.show_grades(g))

                    elif message['type'] == 'admin_students':
                        # 收到班级学生列表
                        grade = message['grade']
                        students = message['students']
                        if hasattr(self, 'admin_window') and self.admin_window.winfo_exists():
                            self.admin_window.after(0, lambda g=grade, s=students: self.show_students(g, s))
                    elif message['type'] == 'refresh_data':
                        # 收到刷新数据
                        self.students = message['students']
                        self.chosen = set(message['chosen'])
                        print(f'刷新数据: {len(self.students)} 个学生')
                        # 在主线程中更新GUI
                        if self.root:
                            self.root.after(0, self.refresh_gui)
                    elif message['type'] == 'shutdown_command':
                        # 收到关闭指令
                        print('收到服务器关闭指令')
                        if self.root:
                            self.root.after(0, lambda: messagebox.showinfo('提示', '服务器要求关闭客户端'))
                            self.root.after(100, self.on_close)
                    elif message['type'] == 'shutdown_confirm':
                         # 收到关闭确认（自己是发起者）
                        print('收到关闭确认，即将关闭本客户端')
                        # 使用 after 延迟关闭，给 Tkinter 时间处理未完成的事件
                        if self.root:
                            self.root.after(200, self.on_close)
                        else:
                            self.on_close()
                        return
                    elif message['type'] == 'chosen_students_list':
                        # 收到选中学生列表
                        students = message['students']
                        if hasattr(self, 'chosen_students_window') and self.chosen_students_window and self.chosen_students_window.winfo_exists():
                            self.chosen_students_window.after(0, lambda s=students: self.show_chosen_students(s))
                    elif message['type'] == 'remove_student_success':
                        # 删除学生成功
                        student = message['student']
                        messagebox.showinfo('成功', f'已将 [{student}] 从选中列表中移除')
                        # 重新获取最新列表
                        self.request_chosen_students_list()
                    elif message['type'] == 'remove_student_failed':
                        # 删除学生失败
                        student = message['student']
                        reason = message['reason']
                        messagebox.showwarning('失败', f'移除失败: {reason}')

                    # 解析成功后清空缓冲区
                    buffer = b''

                except UnicodeDecodeError:
                    # UTF-8解码错误，数据不完整，继续接收
                    # 保留缓冲区中的不完整数据，等待更多数据
                    continue
                except json.JSONDecodeError:
                    # JSON不完整，继续接收数据
                    continue

            except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                # 服务端强制断开连接
                print('服务端强制断开连接')
                self.running = False
                if self.root:
                    self.root.after(0, lambda: messagebox.showerror('错误', '与服务器的连接已断开'))
                    self.root.after(100, self.on_close)
                break

            except Exception as e:
                print(f'接收消息时出错: {e}')
                if self.running:
                    import traceback
                    traceback.print_exc()
                break

    def create_gui(self):
        """创建图形用户界面"""
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title('学生选择系统')
        # 设置为全屏模式
        self.root.attributes('-fullscreen', True)

         # 创建滚动条
        scrollbar = tk.Scrollbar(self.root)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 创建画布，用于支持滚动
        self.canvas = tk.Canvas(self.root, yscrollcommand=scrollbar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.canvas.yview)

        # 创建框架，用于放置按钮
        self.frame = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.frame, anchor=tk.NW)

        # 标题
        title = tk.Label(self.frame, text='学生选择', font=('微软雅黑', 16, 'bold'))
        title.pack(pady=10)

        # 学生按钮网格
        self.grid_frame = tk.Frame(self.frame)
        self.grid_frame.pack(padx=20, pady=10)
        # 计算按钮布局
        row = 0
        col = 0
        max_col = 4  # 每行最多4个按钮

        # 为每个学生创建按钮
        for student in self.students:
            # 根据是否已选择设置按钮颜色和状态
            student_name = student['name'] if isinstance(student, dict) else student
            is_chosen = student_name in self.chosen
            btn = tk.Button(
                self.grid_frame,
                text=student_name,
                width=20,
                height=2,
                font=('微软雅黑', 10),
                bg='lightblue' if not is_chosen else 'gray',  # 未选择蓝色，已选择灰色
                state=tk.NORMAL if not is_chosen else tk.DISABLED,  # 已选择的按钮禁用
                command=lambda s=student: self.select_student(s)
            )
            btn.grid(row=row, column=col, padx=5, pady=5)
            self.buttons[student_name] = btn

            # 更新行列计数器
            col += 1
            if col >= max_col:
                col = 0
                row += 1

        # 更新画布滚动区域大小
        self.frame.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))

        # 连接状态显示
        status_frame = tk.Frame(self.root)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        status = tk.Label(status_frame, text='已连接到服务器', fg='green')
        status.pack()

        # 全部客户端控制区域（密码输入 + 关闭按钮）
        shutdown_frame = tk.Frame(self.root)
        shutdown_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5)
        
        self.shutdown_entry = tk.Entry(shutdown_frame, width=20, show='*', font=('微软雅黑', 10))
        self.shutdown_entry.pack(side=tk.LEFT, padx=5)
        self.shutdown_entry.insert(0, '')  # 初始为空
        
        shutdown_btn = tk.Button(shutdown_frame, text='[!] 关闭全部客户端', width=15, height=1, 
                                font=('微软雅黑', 10), bg='red', fg='white',
                                command=self.shutdown_all_clients)
        shutdown_btn.pack(side=tk.LEFT, padx=5)

        # 刷新按钮和管理员登录区域
        control_frame = tk.Frame(self.root)
        control_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        
        refresh_btn = tk.Button(control_frame, text='[R] 刷新', width=10, height=1, font=('微软雅黑', 10), bg='lightgreen', command=self.refresh_student_list)
        refresh_btn.pack(side=tk.LEFT, padx=5)

        manage_chosen_btn = tk.Button(control_frame, text='管理选中学生', width=15, height=1, font=('微软雅黑', 10), bg='orange', command=self.open_chosen_students_manager)
        manage_chosen_btn.pack(side=tk.LEFT, padx=5)
        

        admin_frame = tk.Frame(self.root)
        admin_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        self.admin_entry = tk.Entry(admin_frame, width=20, show='*', font=('微软雅黑', 10))
        self.admin_entry.pack(side=tk.LEFT, padx=5)
        admin_btn = tk.Button(admin_frame, text='管理员', width=10, height=1, font=('微软雅黑', 10), command=self.admin_login)
        admin_btn.pack(side=tk.LEFT, padx=5)

        # 设置窗口关闭事件处理
        self.root.protocol('WM_DELETE_WINDOW', self.on_close)
        # 启动GUI主循环
        self.root.mainloop()

    def select_student(self, student):
        """
        处理学生选择
        :param student: 被选择的学生对象或姓名
        """
        # 提取学生姓名
        student_name = student['name'] if isinstance(student, dict) else student
        
        # 检查学生是否已被选择
        if student_name in self.chosen:
            messagebox.showwarning('提示', '该学生已被选择')
            return

        try:
            message = {'type': 'select', 'student': student_name}
            if not messagebox.askyesno('确认', f'是否选择 [{student_name}] 进行玩耍？'):
                return
            self.client_socket.send(json.dumps(message).encode('utf-8'))

        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            messagebox.showerror('错误', '与服务器的连接已断开，请重新启动程序')
            self.running = False
            if self.root:
                self.root.after(100, self.on_close)

        except Exception as e:
            messagebox.showerror('错误', f'发送选择请求失败: {e}')

    def update_buttons(self):
        """更新所有按钮的状态"""
        for student_name, btn in self.buttons.items():
            if student_name in self.chosen:
                # 已选择，按钮变灰且禁用
                btn.config(bg='gray', state=tk.DISABLED)
            else:
                # 未选择，按钮蓝色且可用
                btn.config(bg='lightblue', state=tk.NORMAL)

    def shutdown_all_clients(self):
        """关闭所有客户端"""
        """关闭全部客户端"""
        password = self.shutdown_entry.get()
        if password != '123123':
            messagebox.showwarning('错误', '密码错误')
            return
        
        # 确认操作
        if not messagebox.askyesno('警告', '确定要关闭所有客户端吗？\n此操作将断开所有连接！'):
            return
        
        try:
            message = {'type': 'shutdown_all'}
            self.client_socket.send(json.dumps(message).encode('utf-8'))
            # Deleted:messagebox.showinfo('成功', '已发送关闭指令')
            # 不立即显示消息，等待服务器确认后会自动关闭
            self.shutdown_entry.delete(0, tk.END)
        except Exception as e:
            messagebox.showerror('错误', f'发送失败: {e}')

    def refresh_student_list(self):
        """刷新学生列表"""
        try:
            message = {'type': 'refresh_request'}
            self.client_socket.send(json.dumps(message).encode('utf-8'))
            print('发送刷新请求')
        except Exception as e:
            messagebox.showerror('错误', f'刷新失败: {e}')


    def refresh_gui(self):
        """刷新GUI界面 - 清除并重建按钮"""
        # 清除现有按钮
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        
        # 清空按钮字典
        self.buttons = {}
        
        # 重新创建按钮
        row = 0
        col = 0
        max_col = 4
        
        for student in self.students:
            student_name = student['name'] if isinstance(student, dict) else student
            is_chosen = student_name in self.chosen
            btn = tk.Button(
                self.grid_frame,
                text=student_name,
                width=20,
                height=2,
                font=('微软雅黑', 10),
                bg='lightblue' if not is_chosen else 'gray',
                state=tk.NORMAL if not is_chosen else tk.DISABLED,
                command=lambda s=student: self.select_student(s)
            )
            btn.grid(row=row, column=col, padx=5, pady=5)
            self.buttons[student_name] = btn
            
            col += 1
            if col >= max_col:
                col = 0
                row += 1
        
        # 更新画布滚动区域
        self.frame.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))
        
        print(f'GUI刷新完成，共 {len(self.students)} 个学生')

    def admin_login(self):
        """处理管理员登录"""
        password = self.admin_entry.get()
        if password != '123123':
            messagebox.showwarning('错误', '密码错误')
            return
        self.admin_entry.delete(0, tk.END)
        self.open_admin_window()

    def open_admin_window(self):
        """打开管理员窗口"""
        self.admin_window = tk.Toplevel(self.root)
        self.admin_window.title('管理员面板')
        self.admin_window.geometry('400x300')

        title = tk.Label(self.admin_window, text='请选择班级', font=('微软雅黑', 14, 'bold'))
        title.pack(pady=20)

        self.grade_frame = tk.Frame(self.admin_window)
        self.grade_frame.pack(pady=10)

        request = {'type': 'admin_request', 'grade': None}
        try:
            self.client_socket.send(json.dumps(request).encode('utf-8'))

        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            messagebox.showerror('错误', '与服务器的连接已断开')
            self.running = False
            self.admin_window.destroy()
            self.root.after(100, self.on_close)

        except Exception as e:
            messagebox.showerror('错误', f'请求失败: {e}')

    def show_grades(self, grades):
        """显示班级按钮"""
        for widget in self.grade_frame.winfo_children():
            widget.destroy()
        for grade in grades:
            btn = tk.Button(self.grade_frame, text=grade, width=15, height=2, font=('微软雅黑', 10), command=lambda g=grade: self.select_grade(g))
            btn.pack(pady=5)

    def select_grade(self, grade):
        """选择班级后显示学生"""
        for widget in self.grade_frame.winfo_children():
            widget.destroy()
        label = tk.Label(self.grade_frame, text=f'{grade}班级学生：', font=('微软雅黑', 12))
        label.pack(pady=10)
        request = {'type': 'admin_request', 'grade': grade}
        try:
            self.client_socket.send(json.dumps(request).encode('utf-8'))

        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            messagebox.showerror('错误', '与服务器的连接已断开')
            self.running = False
            self.admin_window.destroy()
            self.root.after(100, self.on_close)

        except Exception as e:
            messagebox.showerror('错误', f'请求失败: {e}')

    
    def show_students(self, grade, students):
        """显示学生列表"""
        student_frame = tk.Frame(self.admin_window)
        student_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        scrollbar = tk.Scrollbar(student_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas = tk.Canvas(student_frame, yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=canvas.yview)
        inner_frame = tk.Frame(canvas)
        canvas.create_window((0, 0), window=inner_frame, anchor=tk.NW)
        for student in students:
            if isinstance(student, dict):
                name = student.get('name', str(student))
            else:
                name = student.split()[1] if len(student.split()) > 1 else student
            lbl = tk.Label(inner_frame, text=name, font=('微软雅黑', 10), anchor='w', width=40)
            lbl.pack(fill=tk.X, padx=10, pady=2)
        inner_frame.update_idletasks()
        canvas.config(scrollregion=canvas.bbox(tk.ALL))
        back_btn = tk.Button(self.admin_window, text='返回', width=10, command=self.open_admin_window)
        back_btn.pack(pady=10)

    
    def open_chosen_students_manager(self):
        """打开管理选中学生窗口"""
        # 先验证密码
        password_window = tk.Toplevel(self.root)
        password_window.title('密码验证')
        password_window.geometry('300x150')
        password_window.resizable(False, False)
        
        # 使窗口居中显示
        password_window.transient(self.root)
        password_window.grab_set()
        
        label = tk.Label(password_window, text='请输入密码:', font=('微软雅黑', 12))
        label.pack(pady=15)
        
        password_entry = tk.Entry(password_window, width=20, show='*', font=('微软雅黑', 12))
        password_entry.pack(pady=5)
        password_entry.focus_set()
        
        def verify_password():
            password = password_entry.get()
            if password == '123123':
                password_window.destroy()
                self._open_chosen_students_manager_window()
            else:
                messagebox.showwarning('错误', '密码错误', parent=password_window)
                password_entry.delete(0, tk.END)
                password_entry.focus_set()
        
        def on_enter(event):
            verify_password()
        
        password_entry.bind('<Return>', on_enter)
        
        btn_frame = tk.Frame(password_window)
        btn_frame.pack(pady=10)
        
        confirm_btn = tk.Button(btn_frame, text='确认', width=8, font=('微软雅黑', 10), command=verify_password)
        confirm_btn.pack(side=tk.LEFT, padx=5)
        
        cancel_btn = tk.Button(btn_frame, text='取消', width=8, font=('微软雅黑', 10), command=password_window.destroy)
        cancel_btn.pack(side=tk.LEFT, padx=5)
    
    def _open_chosen_students_manager_window(self):
        """实际打开管理选中学生窗口（密码验证通过后调用）"""
        # 如果窗口已经存在且有效，先销毁它
        if hasattr(self, 'chosen_students_window') and self.chosen_students_window and self.chosen_students_window.winfo_exists():
            try:
                self.chosen_students_window.unbind_all("<MouseWheel>")
            except:
                pass
            self.chosen_students_window.destroy()
        
        # 创建新窗口
        self.chosen_students_window = tk.Toplevel(self.root)
        self.chosen_students_window.title('管理选中学生')
        self.chosen_students_window.geometry('500x400')
        
        title = tk.Label(self.chosen_students_window, text='选中的学生列表', font=('微软雅黑', 14, 'bold'))
        title.pack(pady=10)
        
        info_label = tk.Label(self.chosen_students_window, text='点击按钮可移除该学生', font=('微软雅黑', 10), fg='gray')
        info_label.pack(pady=5)
        
        # 创建滚动框架
        scroll_frame = tk.Frame(self.chosen_students_window)
        scroll_frame.pack(pady=10, fill=tk.BOTH, expand=True, padx=20)
        
        scrollbar = tk.Scrollbar(scroll_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        canvas = tk.Canvas(scroll_frame, yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 使用安全的滚动条配置方法
        def safe_yscroll(*args):
            try:
                scrollbar.set(*args)
            except:
                pass
        
        canvas.config(yscrollcommand=safe_yscroll)
        scrollbar.config(command=canvas.yview)
        
        self.chosen_buttons_frame = tk.Frame(canvas)
        canvas.create_window((0, 0), window=self.chosen_buttons_frame, anchor=tk.NW)
        
        # 请求获取选中的学生列表
        self.request_chosen_students_list()
        
        # 更新画布滚动区域
        def update_scroll(event):
            try:
                canvas.configure(scrollregion=canvas.bbox("all"))
            except:
                pass
        self.chosen_buttons_frame.bind("<Configure>", update_scroll)
        
        # 绑定鼠标滚轮事件
        def _on_mousewheel(event):
            try:
                canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except:
                pass
        
        self._mousewheel_handler = _on_mousewheel
        canvas.bind_all("<MouseWheel>", self._mousewheel_handler)
        
        # 设置窗口关闭事件，清理资源
        def on_window_close():
            try:
                canvas.unbind_all("<MouseWheel>")
            except:
                pass
            try:
                self.chosen_students_window.destroy()
            except:
                pass
            self.chosen_students_window = None
        
        self.chosen_students_window.protocol('WM_DELETE_WINDOW', on_window_close)




    def request_chosen_students_list(self):
        """向服务器请求选中的学生列表"""
        try:
            message = {
                'type': 'chosen_students_request',
                'action': 'get'
            }
            self.client_socket.send(json.dumps(message).encode('utf-8'))
        except Exception as e:
            messagebox.showerror('错误', f'请求失败: {e}')

    def show_chosen_students(self, students):
        """显示选中的学生按钮"""
        # 清除现有按钮
        for widget in self.chosen_buttons_frame.winfo_children():
            widget.destroy()
        
        if not students:
            label = tk.Label(self.chosen_buttons_frame, text='暂无选中的学生', font=('微软雅黑', 12), fg='gray')
            label.pack(pady=20)
            return
        
        # 为每个选中的学生创建按钮
        for student_name in students:
            btn_text = f"{student_name} (已选中)"
            btn = tk.Button(
                self.chosen_buttons_frame,
                text=btn_text,
                width=30,
                height=2,
                font=('微软雅黑', 10),
                bg='lightcoral',
                command=lambda s=student_name: self.remove_chosen_student(s)
            )
            btn.pack(pady=5, padx=10, fill=tk.X)
        
        # 更新滚动区域
        self.chosen_buttons_frame.update_idletasks()

    def remove_chosen_student(self, student_name):
        """移除选中的学生"""
        if messagebox.askyesno('确认', f'确定要将 [{student_name}] 从选中列表中移除吗？'):
            try:
                message = {
                    'type': 'chosen_students_request',
                    'action': 'remove',
                    'student': student_name
                }
                self.client_socket.send(json.dumps(message).encode('utf-8'))
            except Exception as e:
                messagebox.showerror('错误', f'移除失败: {e}')


    
    
    def on_close(self):
        """处理窗口关闭事件"""
        # 标记客户端停止运行
        self.running = False
        
        # 解绑所有鼠标滚轮事件
        try:
            if self.root:
                self.root.unbind_all("<MouseWheel>")
        except:
            pass
        
        # 清理管理选中学生窗口的资源
        if hasattr(self, 'chosen_students_window') and self.chosen_students_window:
            try:
                if self.chosen_students_window.winfo_exists():
                    try:
                        self.chosen_students_window.unbind_all("<MouseWheel>")
                    except:
                        pass
                    self.chosen_students_window.destroy()
            except:
                pass
            self.chosen_students_window = None
        
        # 清理管理员窗口的资源
        if hasattr(self, 'admin_window') and self.admin_window:
            try:
                if self.admin_window.winfo_exists():
                    self.admin_window.destroy()
            except:
                pass
        
        # 销毁GUI窗口
        if self.root:
            try:
                # 先解绑所有事件
                self.root.unbind_all("<MouseWheel>")
                # 延迟一小段时间再销毁，让 pending 的事件处理完
                self.root.after(100, self._final_cleanup)
            except:
                self._final_cleanup()

    def _final_cleanup(self):
        """最终清理"""
        if self.root:
            try:
                self.root.destroy()
            except:
                pass

        # 关闭网络连接
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass



    

if __name__ == '__main__':
    client = StudentClient()
