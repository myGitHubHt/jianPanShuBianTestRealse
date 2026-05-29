import socket
import threading
import json
import time

class StudentServer:
    """学生选择系统服务端类"""

    def __init__(self, host='192.168.60.211', port=9999):
        """
        初始化服务端
        :param host: 服务端监听地址，默认为本地回环地址
        :param port: 服务端监听端口，默认为9999
        """
        self.host = host
        self.port = port
        self.port2 = 9998
        self.server_socket = None
        self.server_socket2 = None
        self.studentYiGeBan = []  # 存储当前选中班级的学生列表
        self.clients = []  # 当前连接的客户端套接字列表
        self.client_info = {}  # 客户端地址信息字典 {client_socket: (ip, port)}
        self.client_info2 = {}  # 客户端地址信息字典 {client_socket: (ip, port)}
        self.all_students = []  # 所有学生列表
        #self.oneClassStudents = []  # 一个班级的学生列表
        self.chosen_students = set()  # 已选择的学生集合
        self.lock = threading.Lock()  # 线程锁，用于保证并发安全
        self.running = True  # 标记服务端是否运行中
        self.stop_event = threading.Event()  # 用于优雅关闭线程的事件
        self.load_students()
        self.class_data = {}  # 存储所有班级及其学生信息
        
        self.connected_clients2 = []  # 当前连接的客户端套接字列表
        self.shutdown_in_progress = False  # 标记是否正在执行关闭操作
    def load_students(self):
        """从students.txt文件加载学生列表"""
        try:
            with open('students.txt', 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        self.all_students.append(line)
            print(f'加载了 {len(self.all_students)} 个学生')
            for student in self.all_students:
                print(student)
            # 将字符串列表转换为字典列表，每个学生都有name和deFen字段
            self.studentYiGeBan = [{'name': student, 'deFen': 0} for student in self.all_students]
        except Exception as e:
            print(f'加载学生文件失败: {e}')


    def handle_client2(self, client_socket):
        """
        处理单个客户端的请求
        :param client_socket: 客户端套接字对象
        """
        try:
             # 将客户端添加到连接列表（带锁保护）
            client_addr = client_socket.getpeername()  # 获取客户端地址
            
                
            with self.lock:
                self.connected_clients2.append(client_socket)
                self.client_info2[client_socket] = client_addr  # 记录客户端信息
                data = json.dumps(self.studentYiGeBan, ensure_ascii=False)
            client_socket.send(data.encode('utf-8'))
            
            # 持续处理客户端请求
            while True:
                try:
                    # 接收完整数据
                    #received_data = self.receive_full_data(client_socket)
                    received_data = client_socket.recv(4096).decode('utf-8')
                    if not received_data:
                        break
                    
                    # 解析接收到的数据
                    try:
                        # 解析JSON数据
                        student_data = json.loads(received_data)
                        
                        with self.lock:
                            # 更新studentYiGeBan中的分数（不依赖于selected_class）
                            if self.studentYiGeBan:
                                for student in self.studentYiGeBan:
                                    #time.sleep(1)
                                    if student['name'] == student_data.get('name'):
                                        student['deFen'] = student_data.get('deFen', student['deFen'])
                                        print(f"✅ 更新分数: {student['name']} = {student['deFen']}")
                                        break
                        # 发送学生数据
                            data = json.dumps(self.studentYiGeBan if self.studentYiGeBan else [], ensure_ascii=False)
                        client_socket.send(data.encode('utf-8'))
                        # 等待一段时间再发送下一次数据
                        #time.sleep(0.2)

                    except json.JSONDecodeError:
                        # 如果不是JSON格式，可能是游戏开始消息
                        print("接收到的数据格式错误")
                        continue

                except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError) as e:
                    # 客户端强制断开连接
                    print(f"⚠️ 客户端强制断开: {e}")
                    break
                except Exception as e:
                    print(f"接收数据时出错: {e}")
                    # 不要立即断开连接，继续尝试
                    time.sleep(0.5)
                    continue

        except Exception as e:
            print(f'处理客户端时出错: {e}')
        finally:
            # 清理资源：移除客户端连接并关闭套接字
            with self.lock:
                if client_socket in self.connected_clients2:
                    self.connected_clients2.remove(client_socket)
            try:
                client_socket.close()
            except:
                pass
            print(f'客户端断开连接')

    def gameHuDongSocket(self):
        """启动服务端，开始监听游戏开始后客户端连接"""
        try:
            # 创建TCP套接字
            self.server_socket2 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # 设置端口复用，避免关闭后无法立即重启
            self.server_socket2.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # 绑定地址和端口
            self.server_socket2.bind((self.host, self.port2))
            # 开始监听连接请求
            self.server_socket2.listen(5)
            # 设置accept超时，避免无限阻塞
            self.server_socket2.settimeout(1.0)
            print(f'服务端启动，监听 {self.host}:{self.port2}')
            print('按 Ctrl+C 退出')
            print('-' * 50)

            # 主循环：接受客户端连接
            while self.running and not self.stop_event.is_set():
                try:
                    # 接受客户端连接（带超时）
                    client_socket, client_addr = self.server_socket2.accept()
                    print(f'客户端连接: {client_addr}')
                    # 为每个客户端创建独立的处理线程
                    client_thread = threading.Thread(target=self.handle_client2, args=(client_socket,))
                    client_thread.daemon = True  # 设置为守护线程，主进程退出时自动结束
                    client_thread.start()
                except socket.timeout:
                    # 超时后继续循环检查停止标志
                    continue
                except OSError as e:
                    if self.running:
                        print(f'accept出错: {e}')
                    break
                except KeyboardInterrupt:
                    # 捕获Ctrl+C信号，正常退出
                    print('接收到退出信号')
                    self.stop()
                    return
        except Exception as e:
            print(f'服务端启动出错: {e}')
            import traceback
            traceback.print_exc()
            self.stop()
        finally:
            if self.server_socket2:
                try:
                    self.server_socket2.close()
                except:
                    pass

    def start(self):
        """启动服务端，开始监听客户端连接"""
        try:
            # 创建TCP套接字
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # 设置端口复用，避免关闭后无法立即重启
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # 绑定地址和端口
            self.server_socket.bind((self.host, self.port))
            # 开始监听连接请求
            self.server_socket.listen(20)
            # 设置套接字为非阻塞模式
            self.server_socket.setblocking(False)
            print(f'服务端启动，监听 {self.host}:{self.port}')
            print('按 Ctrl+C 退出')
            print('-' * 50)

            last_status_time = time.time()  # 上次打印状态的时间

            # 主循环：接受客户端连接
            while self.running and not self.stop_event.is_set():
                try:
                    # 接受客户端连接（非阻塞）
                    try:
                        client_socket, client_addr = self.server_socket.accept()
                        print(f'客户端连接: {client_addr}')
                        # 为每个客户端创建独立的处理线程
                        client_thread = threading.Thread(target=self.handle_client, args=(client_socket,))
                        client_thread.daemon = True  # 设置为守护线程，主进程退出时自动结束
                        client_thread.start()
                    except BlockingIOError:
                        # 没有连接时的正常情况，继续循环
                        pass

                    # 每隔1秒打印一次状态
                    current_time = time.time()
                    if current_time - last_status_time >= 2:
                        self.print_status()
                        last_status_time = current_time

                    # 短暂睡眠，避免CPU占用过高
                    time.sleep(0.1)
                except KeyboardInterrupt:
                    # 捕获Ctrl+C信号，正常退出
                    print('接收到退出信号')
                    self.stop()
                    return
        except Exception as e:
            print(f'服务端启动出错: {e}')
            import traceback
            traceback.print_exc()
            self.stop()

    def handle_client(self, client_socket):
        """
        处理单个客户端的请求
        :param client_socket: 客户端套接字对象
        """
        client_addr = None
        try:
            # 为客户端套接字设置为阻塞模式
            client_socket.setblocking(True)
            client_addr = client_socket.getpeername()  # 获取客户端地址
            with self.lock:
                self.clients.append(client_socket)
                self.client_info[client_socket] = client_addr  # 记录客户端信息

            # 发送初始学生列表给客户端
            self.send_student_list(client_socket)

            # 循环接收客户端消息
            while self.running and not self.stop_event.is_set():
                try:
                    # 使用select来设置超时，以便能够检查stop_event
                    client_socket.settimeout(0.5)
                    data = client_socket.recv(4096)
                    if not data:
                        # 客户端断开连接
                        break

                    # 解析JSON消息
                    message = json.loads(data.decode('utf-8'))
                    if message['type'] == 'select':
                        student = message['student']
                        self.handle_selection(client_socket, student)
                    elif message['type'] == 'admin_request':
                        grade = message.get('grade')
                        self.handle_admin_request(client_socket, grade)
                    elif message['type'] == 'refresh_request':
                        # 处理刷新请求
                        self.handle_refresh_request(client_socket)
                    elif message['type'] == 'shutdown_all':
                        #print('⚠️ 收到关闭所有客户端指令') 
                        # 处理关闭所有客户端请求
                        self.handle_shutdown_all(client_socket)
                    elif message['type'] == 'chosen_students_request':
                        # 处理选中学生管理请求
                        action = message.get('action')
                        student = message.get('student')
                        self.handle_chosen_students_request(client_socket, action, student)
                except socket.timeout:
                    # 超时，继续循环检查停止标志
                    continue
                except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError) as e:
                    # 客户端强制断开连接
                    # 客户端强制断开连接或套接字错误
                    if self.running:
                        print(f'客户端断开连接: {e}')
                    break
                except Exception as e:
                    if self.running:
                        print(f'处理客户端消息时出错: {e}')
                    break
        except Exception as e:
            print(f'处理客户端时出错: {e}')
        finally:
            # 清理资源：移除客户端连接并关闭套接字
            with self.lock:
                if client_socket in self.clients:
                    self.clients.remove(client_socket)
                if client_socket in self.client_info:
                    del self.client_info[client_socket]  # 移除客户端信息
            try:
                client_socket.close()
            except:
                pass
            print(f'客户端断开连接: {client_addr}')

    def handle_selection(self, client_socket, student):
        """
        处理学生选择请求
        :param client_socket: 客户端套接字
        :param student: 被选择的学生姓名
        """
        # 先获取锁处理核心逻辑
        with self.lock:  # 加锁保证线程安全
            if student not in self.chosen_students:
                # 学生未被选择，接受选择
                self.chosen_students.add(student)
                success = True
                response = {'type': 'select_success', 'student': student}
            else:
                # 学生已被选择，拒绝选择
                success = False
                response = {'type': 'select_failed', 'student': student, 'reason': '该学生已被选择'}
        
        # 释放锁后再进行网络操作
        try:
            client_socket.send(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            # 只有选择成功才广播
            if success:
                # 注意：broadcast_status 中不再需要锁，因为这里已经释放了
                self.broadcast_status()
        except Exception as e:
            print(f'发送响应失败: {e}')

    def send_student_list(self, client_socket):
        """
        发送学生列表给客户端
        :param client_socket: 目标客户端套接字
        """
        data = {
            'type': 'student_list',
            'students': self.studentYiGeBan,
            'chosen': list(self.chosen_students)
        }
        try:
            client_socket.send(json.dumps(data, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f'发送学生列表失败: {e}')

    def handle_refresh_request(self, client_socket):
        """
        处理刷新请求，发送最新的studentYiGeBan数据
        :param client_socket: 客户端套接字
        """
        print(f'收到刷新请求，发送当前学生数据: {len(self.studentYiGeBan)} 个学生')
        data = {
            'type': 'refresh_data',
            'students': self.studentYiGeBan,
            'chosen': list(self.chosen_students)
        }
        try:
            client_socket.send(json.dumps(data, ensure_ascii=False).encode('utf-8'))
            print('刷新数据发送成功')
        except Exception as e:
            print(f'发送刷新数据失败: {e}')

    def handle_shutdown_all(self, client_socket):
        """
        处理关闭所有客户端请求
        :param client_socket: 发起请求的客户端套接字
        """
        # 防止重复执行
        if self.shutdown_in_progress:
            print('关闭操作已在进行中，忽略重复请求')
            return
        
        self.shutdown_in_progress = True
        print('⚠️ 收到关闭所有客户端指令')
        
           # 先给发起请求的客户端发送确认
        try:
            confirm_message = json.dumps({'type': 'shutdown_confirm'}, ensure_ascii=False).encode('utf-8')
            client_socket.send(confirm_message)
            print('已发送确认消息给发起客户端')
        except Exception as e:
            print(f'发送确认消息失败: {e}')
        # 向所有其他客户端发送关闭指令
        shutdown_message = json.dumps({'type': 'shutdown_command'}, ensure_ascii=False).encode('utf-8')
        
         # 向所有游戏端客户端发送关闭指令
        game_closed_count = 0
        game_failed_count = 0
        for client in self.clients[:]:
            try:
                client.send(shutdown_message)
                game_closed_count += 1
            except Exception as e:
                game_failed_count += 1
                print(f'发送游戏端关闭指令失败: {e}')
        
        print(f'已向 {closed_count} 个客户端发送关闭指令，{failed_count} 个失败')
        # 向所有游戏端客户端发送关闭指令
        game_closed_count = 0
        game_failed_count = 0
        for client in self.connected_clients2[:]:
            try:
                client.send(shutdown_message)
                game_closed_count += 1
            except Exception as e:
                game_failed_count += 1
                print(f'发送游戏端关闭指令失败: {e}')
        
        print(f'已向 {game_closed_count} 个游戏端客户端发送关闭指令，{game_failed_count} 个失败')
        # 给管理端客户端一些时间处理
        # 给客户端一些时间处理
        import time
        time.sleep(0.3)
        # 然后关闭所有游戏端客户端连接
        for client in self.connected_clients2[:]:
            try:
                client.close()
            except Exception as e:
                print(f'关闭游戏端连接失败: {e}')
        
        print(f'已关闭 {game_closed_count} 个游戏端客户端连接')
        # 重置标志（虽然客户端都会断开，但为了安全）
        self.shutdown_in_progress = False
        print('✅ 关闭指令已发送，等待客户端自行断开...')

    def handle_admin_request(self, client_socket, grade):
        """
        处理管理员请求
        :param client_socket: 客户端套接字
        :param grade: 班级名称，如果为None则返回所有班级列表
        """
        if grade is None:
            grades = list(set([s.split()[0] for s in self.all_students]))
            response = {'type': 'admin_grades', 'grades': sorted(grades)}
        else:
            students_in_grade = [{'name': s.split()[1], 'deFen': 0} for s in self.all_students if s.startswith(grade + ' ')]
            response = {'type': 'admin_students', 'grade': grade, 'students': students_in_grade}
            self.studentYiGeBan = students_in_grade
           
                        
        # 启动游戏互动socket服务（只启动一次）
        if not hasattr(self, '_game_socket_started') or not self._game_socket_started:
            client_thread = threading.Thread(target=self.gameHuDongSocket)
            client_thread.daemon = True  # 设置为守护线程，主进程退出时自动结束
            client_thread.start()
            self._game_socket_started = True

    
        try:
            client_socket.send(json.dumps(response, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f'发送管理员响应失败: {e}')

    def handle_chosen_students_request(self, client_socket, action=None, student=None):
        """
        处理选中学生管理请求
        :param client_socket: 客户端套接字
        :param action: 动作类型，'get'获取列表，'remove'删除学生
        :param student: 学生姓名（仅在action为'remove'时需要）
        """
        with self.lock:
            if action == 'get':
                # 返回当前选中的学生列表
                chosen_list = list(self.chosen_students)
                response = {
                    'type': 'chosen_students_list',
                    'students': chosen_list
                }
            elif action == 'remove' and student:
                # 从选中列表中删除指定学生
                if student in self.chosen_students:
                    self.chosen_students.discard(student)
                    response = {
                        'type': 'remove_student_success',
                        'student': student
                    }
                    # 广播状态更新给所有客户端
                    self.broadcast_status()
                else:
                    response = {
                        'type': 'remove_student_failed',
                        'student': student,
                        'reason': '该学生不在选中列表中'
                    }
            else:
                response = {
                    'type': 'error',
                    'reason': '无效的操作'
                }
        
        try:
            client_socket.send(json.dumps(response, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f'发送选中学生响应失败: {e}')

    def broadcast_status(self):
        """向所有已连接的客户端广播当前选择状态"""
        data = {
            'type': 'status_update',
            'chosen': list(self.chosen_students)
        }
        message = json.dumps(data, ensure_ascii=False).encode('utf-8')

        # 遍历所有客户端，发送状态更新
        # 注意：这里不需要锁，因为调用此方法的地方已经加锁
        for client in self.clients[:]:
            try:
                client.send(message)
            except:
                # 发送失败，移除无效连接
                with self.lock:
                    if client in self.clients:
                        self.clients.remove(client)
                    if client in self.client_info:
                        del self.client_info[client]

    def print_status(self):
        """打印当前客户端状态"""
        
        with self.lock:
            client_count = len(self.clients)
            print(f'[{time.strftime("%H:%M:%S")}] 客户端数量: {client_count}')
            if client_count > 0:
                print('  客户端列表:')
                for i, (sock, addr) in enumerate(self.client_info.items(), 1):
                    print(f'    {i}. {addr[0]}:{addr[1]}')
            client_count2 = len(self.connected_clients2)
            print(f'[{time.strftime("%H:%M:%S")}] 客户端数量: {client_count2}')
            if client_count2 > 0:
                print('  客户端列表:')
                for i, (sock, addr) in enumerate(self.client_info2.items(), 1):
                    print(f'    {i}. {addr[0]}:{addr[1]}')

    def stop(self):
        """停止服务端，关闭所有连接"""
        self.running = False  # 标记服务端停止
        self.stop_event.set()  # 通知所有线程停止

        # 关闭所有客户端连接
        for client in self.clients[:]:  # 使用切片复制，避免修改时出错
            try:
                client.close()
            except:
                pass
        self.clients.clear()

        # 关闭所有游戏客户端连接
        for client in self.connected_clients2[:]:  # 使用切片复制，避免修改时出错
            try:
                client.close()
            except:
                pass
        self.connected_clients2.clear()

        # 关闭监听套接字
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        if self.server_socket2:
            try:
                self.server_socket2.close()
            except:
                pass

        print('服务端已停止')

if __name__ == '__main__':
    import sys
    server = StudentServer()
    try:
        server.start()
    except KeyboardInterrupt:
        print('服务端停止')
        server.stop()
        # 退出进程，避免线程清理时的异常
        sys.exit(0)
    except Exception as e:
        print(f'服务端异常退出: {e}')
        server.stop()
        sys.exit(1)
