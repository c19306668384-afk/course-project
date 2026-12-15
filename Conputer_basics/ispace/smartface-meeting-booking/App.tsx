import React, { useState, useEffect, useRef } from 'react';
import Layout from './components/Layout';
// --- 关键修改：引用真实的 API 文件 ---
import { api } from './services/api'; 
import { MeetingRoom, RoomStatus, User, Booking } from './types';
import { Search, MapPin, Users, Monitor, Mic, Clock, ChevronLeft, Camera, CheckCircle, AlertCircle, CalendarClock, Trash2, ScanFace, Calendar, Lock, Unlock, Plus, X, UserCheck, Shield, Settings, ArrowRight, ChevronRight, Bell, UserCircle, Fingerprint, Hash, Briefcase, FileText, Key, Check, Ban, Loader2, Play } from 'lucide-react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, 
  PieChart, Pie, Cell 
} from 'recharts';

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8'];

// --- SUB-COMPONENTS ---

// 1. Room List Component
const RoomList = ({ 
  rooms, 
  onBookClick 
}: { 
  rooms: MeetingRoom[], 
  onBookClick: (room: MeetingRoom) => void 
}) => {
  const [filter, setFilter] = useState('');

  const getStatusDot = (status: RoomStatus) => {
    switch (status) {
      case RoomStatus.AVAILABLE: return 'bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]';
      case RoomStatus.OCCUPIED: return 'bg-red-500';
      case RoomStatus.RESERVED: return 'bg-orange-500';
      default: return 'bg-gray-400';
    }
  };

  const filteredRooms = rooms.filter(r => 
    r.name.includes(filter) || r.equipment.some(e => e.toLowerCase().includes(filter.toLowerCase()))
  );

  return (
    <div className="space-y-8 animate-in fade-in duration-700 slide-in-from-bottom-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-4xl font-bold text-gray-900 tracking-tight">会议室预约</h1>
          <p className="text-gray-500 mt-2 font-medium">高效办公，从这里开始</p>
        </div>
        
        <div className="relative group">
           <Search className="absolute left-3 top-3 text-gray-400 group-focus-within:text-blue-500 transition-colors" size={18} />
           <input 
             type="text" 
             placeholder="搜索会议室..." 
             className="w-72 bg-white pl-10 pr-4 py-2.5 rounded-xl border-none shadow-sm focus:ring-2 focus:ring-blue-500/20 text-sm font-medium transition-all placeholder:text-gray-400"
             value={filter}
             onChange={(e) => setFilter(e.target.value)}
           />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
        {filteredRooms.map(room => (
          <div 
            key={room.id} 
            onClick={() => onBookClick(room)}
            className="group relative bg-white rounded-[2rem] overflow-hidden shadow-[0_10px_30px_-10px_rgba(0,0,0,0.05)] hover:shadow-[0_20px_40px_-15px_rgba(0,0,0,0.1)] transition-all duration-300 hover:-translate-y-1 cursor-pointer border border-gray-100/50"
          >
            <div className="h-64 relative overflow-hidden">
              <div className="absolute inset-0 bg-linear-to-t from-black/60 via-transparent to-transparent z-10 opacity-60 group-hover:opacity-40 transition-opacity" />
              <img 
                src={room.imageUrl} 
                alt={room.name} 
                className="w-full h-full object-cover transform group-hover:scale-110 transition-transform duration-700 ease-out" 
              />
              <div className="absolute top-4 right-4 z-20 bg-white/30 backdrop-blur-md border border-white/20 px-3 py-1.5 rounded-full flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${getStatusDot(room.status)} animate-pulse`} />
                <span className="text-xs font-semibold text-white drop-shadow-sm">
                  {room.status === RoomStatus.AVAILABLE ? '空闲' : room.status === RoomStatus.OCCUPIED ? '使用中' : '已预定'}
                </span>
              </div>
            </div>

            <div className="p-6 relative">
              <div className="absolute -top-6 right-6 w-12 h-12 bg-white rounded-full shadow-lg flex items-center justify-center text-blue-600 opacity-0 scale-75 group-hover:opacity-100 group-hover:scale-100 transition-all duration-300 z-20">
                <Plus size={24} />
              </div>

              <h3 className="text-xl font-bold text-gray-900 tracking-tight mb-1">{room.name}</h3>
              <div className="flex items-center text-gray-500 text-sm mb-4">
                <MapPin size={14} className="mr-1.5" />
                {room.location}
              </div>

              <div className="flex gap-2 flex-wrap">
                 <div className="px-3 py-1 bg-gray-100 rounded-lg text-xs font-semibold text-gray-600 flex items-center">
                    <Users size={12} className="mr-1.5" /> {room.capacity}
                 </div>
                 {(room.equipment || []).slice(0, 2).map(eq => (
                   <span key={eq} className="px-3 py-1 bg-gray-100 rounded-lg text-xs font-semibold text-gray-600">
                     {eq}
                   </span>
                 ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// 2. Booking Process
const BookingForm = ({ 
  room, 
  user, 
  onBack, 
  onSuccess, 
  onRequireFace 
}: { 
  room: MeetingRoom, 
  user: User, 
  onBack: () => void, 
  onSuccess: () => void,
  onRequireFace: () => void
}) => {
  const [formData, setFormData] = useState({
    date: new Date().toISOString().split('T')[0],
    startTime: '09:00',
    endTime: '10:00',
    purpose: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    setError('');

    // --- ✅ 新增：时间有效性校验 ---
    const now = new Date();
    // 构造预约的 Date 对象 (兼容 iOS/Safari 的写法: YYYY-MM-DDTHH:mm)
    const bookingDateTime = new Date(`${formData.date}T${formData.startTime}`);

    // 如果预约时间 < 当前时间，报错
    if (bookingDateTime < now) {
        setError('不能预约过去的时间，请重新选择');
        return;
    }

    if (!formData.purpose) { setError('请填写会议用途'); return; }
    if (formData.startTime >= formData.endTime) { setError('时间设置有误'); return; }
    // 注意：虽然前端校验了，但后端才是权威。可以放宽前端校验让后端返回具体错误
    // if (!user.hasFaceRegistered) { onRequireFace(); return; }

    setLoading(true);
    try {
      const res = await api.createBooking(user.token, {
        roomId: room.id,
        roomName: room.name,
        userId: user.id, // 确保传 userId
        userName: user.name,
        ...formData
      });
      if (res.success) onSuccess();
      else setError(res.message || '预约失败');
    } catch (e) {
      setError('网络异常');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto mt-6 animate-in slide-in-from-right-8 duration-500">
      <div className="flex items-center mb-8">
        <button 
          onClick={onBack} 
          className="mr-4 w-10 h-10 rounded-full bg-white shadow-sm border border-gray-100 flex items-center justify-center text-gray-600 hover:text-blue-600 hover:scale-105 transition-all"
        >
          <ChevronLeft size={20} />
        </button>
        <h2 className="text-3xl font-bold text-gray-900 tracking-tight">新预约</h2>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Room Info Card */}
        <div className="lg:col-span-1">
           <div className="bg-white rounded-3xl p-6 shadow-sm border border-gray-100/50 relative overflow-hidden">
             <div className="absolute top-0 left-0 w-full h-24 bg-blue-50/50 z-0" />
             <div className="relative z-10">
                <div className="w-16 h-16 rounded-2xl bg-white shadow-md mb-4 overflow-hidden">
                   <img src={room.imageUrl} className="w-full h-full object-cover" />
                </div>
                <h3 className="font-bold text-xl text-gray-900 leading-tight mb-1">{room.name}</h3>
                <p className="text-gray-500 text-sm mb-4">{room.location}</p>
                <div className="space-y-2">
                   <div className="flex items-center text-sm text-gray-600 bg-gray-50 p-2 rounded-lg">
                      <Clock size={16} className="text-blue-500 mr-2" />
                      {room.openTime} - {room.closeTime}
                   </div>
                   <div className="flex items-center text-sm text-gray-600 bg-gray-50 p-2 rounded-lg">
                      <Users size={16} className="text-blue-500 mr-2" />
                      容纳 {room.capacity} 人
                   </div>
                </div>
             </div>
           </div>
        </div>

        {/* Right Column: iOS Style Form */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
               <span className="font-medium text-gray-900">日期</span>
               <input 
                 type="date"
                 min={new Date().toISOString().split('T')[0]}
                 className="text-right border-none focus:ring-0 text-gray-600 font-medium bg-transparent"
                 value={formData.date}
                 onChange={e => setFormData({...formData, date: e.target.value})}
               />
            </div>
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
               <span className="font-medium text-gray-900">开始时间</span>
               <input 
                 type="time"
                 className="text-right border-none focus:ring-0 text-blue-600 font-bold bg-transparent"
                 value={formData.startTime}
                 onChange={e => setFormData({...formData, startTime: e.target.value})}
               />
            </div>
            <div className="px-6 py-4 flex items-center justify-between">
               <span className="font-medium text-gray-900">结束时间</span>
               <input 
                 type="time"
                 className="text-right border-none focus:ring-0 text-blue-600 font-bold bg-transparent"
                 value={formData.endTime}
                 onChange={e => setFormData({...formData, endTime: e.target.value})}
               />
            </div>
          </div>

          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden p-4">
             <textarea 
               className="w-full h-32 border-none resize-none focus:ring-0 p-2 text-gray-900 placeholder:text-gray-400"
               placeholder="会议主题与备注..."
               value={formData.purpose}
               onChange={e => setFormData({...formData, purpose: e.target.value})}
             />
          </div>

          {error && (
            <div className="text-red-500 text-sm font-medium flex items-center px-2 animate-pulse">
               <AlertCircle size={16} className="mr-2" /> {error}
            </div>
          )}

          <button 
            onClick={handleSubmit}
            disabled={loading}
            className="w-full py-4 bg-blue-600 hover:bg-blue-500 text-white rounded-2xl font-bold text-lg shadow-lg shadow-blue-500/30 transition-all hover:-translate-y-0.5 active:scale-95 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? '处理中...' : '确认预约'}
          </button>
        </div>
      </div>
    </div>
  );
};

// 3. Face Capture (升级版：多动作引导)
const FaceCapture = ({ user, onSuccess }: { user: User, onSuccess: () => void }) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  
  // 状态机：0=未开始, 1=正脸, 2=微左侧, 3=微右侧, 4=上传中, 5=成功
  const [step, setStep] = useState(0);
  const [capturedImages, setCapturedImages] = useState<string[]>([]);
  
  const STEPS_INFO = [
      { title: "准备录入", desc: "请保持光线充足，不要佩戴口罩", action: "开启摄像头" },
      { title: "请正对屏幕", desc: "保持头部端正，注视摄像头", action: "拍摄正脸" },
      { title: "请微微向左转", desc: "侧脸约 15 度，不要转太大", action: "拍摄左侧" },
      { title: "请微微向右转", desc: "侧脸约 15 度，不要转太大", action: "拍摄右侧" },
      { title: "正在分析...", desc: "正在融合多帧特征数据", action: "处理中" },
      { title: "录入成功", desc: "您现在可以使用刷脸门禁了", action: "完成" }
  ];

  const startCamera = async () => {
    try {
      const ms = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: 400, height: 400 } });
      setStream(ms);
      if (videoRef.current) videoRef.current.srcObject = ms;
      setStep(1); // 进入第一步
    } catch(e) { alert('摄像头启动失败'); }
  };

  const captureAndNext = () => {
     if(videoRef.current && canvasRef.current) {
        // 拍照
        canvasRef.current.getContext('2d')?.drawImage(videoRef.current, 0, 0);
        const img = canvasRef.current.toDataURL('image/jpeg');
        
        // 存入临时数组
        const newImages = [...capturedImages, img];
        setCapturedImages(newImages);

        // 如果是最后一步(第3张拍完)，触发上传
        if (step === 3) {
            handleUpload(newImages);
        } else {
            setStep(step + 1); // 下一步
        }
     }
  };

  const handleUpload = async (images: string[]) => {
     setStep(4); // 显示上传中
     // 停止摄像头
     stream?.getTracks().forEach(t=>t.stop());
     
     const res = await api.uploadFace(user.token, images);
     
     if (res && (res.success || (res as any).status === 'success')) {
        setStep(5); // 成功
        setTimeout(onSuccess, 2000);
     } else {
         alert(res.message || '录入失败，请重试');
         setStep(0); // 重置
         setCapturedImages([]);
     }
  };

  const currentInfo = STEPS_INFO[step];

  if (step === 5) return (
    <div className="flex flex-col items-center justify-center py-20 animate-in zoom-in">
       <div className="w-24 h-24 bg-green-500 rounded-full flex items-center justify-center shadow-lg shadow-green-500/30 mb-6">
         <CheckCircle size={48} className="text-white" />
       </div>
       <h2 className="text-2xl font-bold text-gray-900">特征录入完成</h2>
       <p className="text-gray-500 mt-2">已建立高精度人脸模型</p>
    </div>
  );

  return (
    <div className="flex flex-col items-center justify-center py-10 max-w-md mx-auto">
       {/* 进度条 */}
       <div className="flex gap-2 mb-8">
           {[1, 2, 3].map(i => (
               <div key={i} className={`h-2 w-16 rounded-full transition-all duration-500 ${step >= i ? 'bg-blue-600' : 'bg-gray-200'}`} />
           ))}
       </div>

       <h1 className="text-3xl font-bold text-gray-900 mb-2 transition-all">{currentInfo.title}</h1>
       <p className="text-gray-500 mb-8 h-6 text-center">{currentInfo.desc}</p>

       <div className="relative w-72 h-72 rounded-full overflow-hidden bg-gray-100 ring-8 ring-white shadow-2xl mb-10 transition-all duration-300">
          {step === 0 && (
             <div className="absolute inset-0 flex flex-col items-center justify-center text-gray-400 bg-gray-50">
                <ScanFace size={64} strokeWidth={1.5} />
             </div>
          )}
          
          <video ref={videoRef} autoPlay playsInline className={`w-full h-full object-cover scale-x-[-1] ${step === 0 || step === 4 ? 'hidden' : ''}`} />
          
          {/* 步骤 4 显示加载动画 */}
          {step === 4 && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/5 backdrop-blur-sm">
                  <Loader2 size={64} className="text-blue-600 animate-spin" />
              </div>
          )}

          <canvas ref={canvasRef} width={400} height={400} className="hidden" />
          
          {/* 辅助对焦框 */}
          {step > 0 && step < 4 && (
             <div className="absolute inset-0 border-4 border-blue-400/30 rounded-full animate-pulse pointer-events-none"></div>
          )}
       </div>

       <div className="w-full max-w-xs">
          {step === 0 ? (
            <button onClick={startCamera} className="w-full py-4 bg-blue-600 text-white rounded-2xl font-bold shadow-lg shadow-blue-500/30 hover:bg-blue-500 transition-all">
                {currentInfo.action}
            </button>
          ) : (
            <button 
                onClick={captureAndNext} 
                disabled={step === 4}
                className="w-full py-4 bg-blue-600 text-white rounded-2xl font-bold shadow-lg hover:bg-blue-500 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
                {step === 4 ? <Loader2 className="animate-spin"/> : <Camera size={20}/>}
                {currentInfo.action}
            </button>
          )}
       </div>
    </div>
  );
};

// 4. My Bookings List
const MyBookingsList = ({ user }: { user: User }) => {
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchBookings = () => {
      api.getMyBookings(user.token).then(res => {
       if (res.success && res.data) setBookings(res.data);
       setLoading(false);
    });
  };

  useEffect(() => {
    fetchBookings();
  }, [user]);

  const handleCancel = async (bookingId: string) => {
    if (!window.confirm('确定要取消这个预约吗？')) return;
    const res = await api.cancelBooking(user.token, bookingId);
    if (res.success) {
      fetchBookings();
    } else {
      alert(res.message || '取消失败');
    }
  };

  if (loading) return <div className="p-8 text-center text-gray-500">加载中...</div>;

  return (
    <div className="space-y-6 animate-in fade-in">
      <h1 className="text-3xl font-bold text-gray-900">我的预约</h1>
      <div className="grid gap-4">
         {bookings.length === 0 ? (
             <div className="text-gray-400 py-20 text-center bg-white rounded-3xl border border-gray-100">暂无预约记录</div>
         ) : (
             bookings.map(b => (
                <div key={b.id} className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100 flex flex-col md:flex-row md:items-center justify-between gap-4 transition-all hover:shadow-md">
                    <div className="flex-1">
                        <div className="flex items-center gap-3 mb-3">
                            <span className="font-bold text-xl text-gray-900">{b.roomName}</span>
                            <span className={`px-2.5 py-1 rounded-lg text-[11px] font-bold uppercase tracking-wider ${
                                b.status === 'CONFIRMED' ? 'bg-green-100 text-green-700' :
                                b.status === 'CHECKED_IN' ? 'bg-blue-100 text-blue-700' : 
                                b.status === 'COMPLETED' ? 'bg-gray-100 text-gray-500' : 
                                b.status === 'CANCELLED' ? 'bg-gray-100 text-gray-400' : 'bg-red-100 text-red-700'
                            }`}>{
                                b.status === 'CANCELLED' ? '已取消' : 
                                b.status === 'PENDING' ? '待审核' : 
                                b.status === 'CONFIRMED' ? '已批准' :
                                b.status === 'CHECKED_IN' ? '使用中' : // ✅ 新增：中文显示
                                b.status === 'COMPLETED' ? '已结束' : b.status
                              }</span>
                        </div>
                        <div className="flex flex-wrap items-center text-gray-500 text-sm gap-x-6 gap-y-2">
                            <div className="flex items-center bg-gray-50 px-3 py-1.5 rounded-lg"><Calendar size={15} className="mr-2 text-blue-500"/> {b.date}</div>
                            <div className="flex items-center bg-gray-50 px-3 py-1.5 rounded-lg"><Clock size={15} className="mr-2 text-blue-500"/> {b.startTime} - {b.endTime}</div>
                        </div>
                        <div className="mt-3 text-sm text-gray-600 pl-1 border-l-2 border-gray-200">
                           {b.purpose}
                        </div>
                    </div>

                    {(b.status === 'CONFIRMED' || b.status === 'PENDING') && (
                       <button 
                         onClick={() => handleCancel(b.id)}
                         className="px-4 py-2 bg-red-50 text-red-600 hover:bg-red-100 rounded-xl text-sm font-bold transition-colors flex items-center justify-center shrink-0"
                       >
                         <Trash2 size={16} className="mr-2" />
                         取消预约
                       </button>
                    )}
                </div>
             ))
         )}
      </div>
    </div>
  );
};

// 5. User Info
const UserInfo = ({ user }: { user: User }) => {
   return (
     <div className="max-w-2xl mx-auto space-y-8 animate-in fade-in">
       <h1 className="text-3xl font-bold text-gray-900">用户信息</h1>
       
       <div className="flex flex-col items-center mb-8">
          <div className="w-28 h-28 bg-linear-to-b from-gray-100 to-gray-200 rounded-full flex items-center justify-center text-4xl font-bold text-gray-400 border-4 border-white shadow-lg mb-4">
             {user.name[0]}
          </div>
          <h2 className="text-2xl font-bold text-gray-900">{user.name}</h2>
          <p className="text-gray-500 font-medium">{user.role === 'student' ? 'Student' : user.role === 'admin' ? 'Administrator' : 'Faculty'}</p>
       </div>

       <div className="space-y-6">
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
             <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between hover:bg-gray-50 transition-colors cursor-default">
                <div className="flex items-center gap-3">
                   <div className="w-8 h-8 rounded-lg bg-blue-500 flex items-center justify-center text-white"><Fingerprint size={18}/></div>
                   <span className="font-medium text-gray-900">用户 ID</span>
                </div>
                <span className="text-gray-500 font-mono text-sm">{user.id}</span>
             </div>
             <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between hover:bg-gray-50 transition-colors cursor-default">
                <div className="flex items-center gap-3">
                   <div className="w-8 h-8 rounded-lg bg-green-500 flex items-center justify-center text-white"><Briefcase size={18}/></div>
                   <span className="font-medium text-gray-900">所属部门</span>
                </div>
                <span className="text-gray-500">{user.department || '未设置'}</span>
             </div>
             <div className="px-6 py-4 flex items-center justify-between hover:bg-gray-50 transition-colors cursor-default">
                <div className="flex items-center gap-3">
                   <div className="w-8 h-8 rounded-lg bg-purple-500 flex items-center justify-center text-white"><ScanFace size={18}/></div>
                   <span className="font-medium text-gray-900">面容 ID 状态</span>
                </div>
                <div className="flex items-center gap-2">
                   <span className={`text-sm font-medium ${user.hasFaceRegistered ? 'text-green-600' : 'text-red-500'}`}>
                      {user.hasFaceRegistered ? '已录入' : '未录入'}
                   </span>
                   <ChevronRight size={16} className="text-gray-300" />
                </div>
             </div>
          </div>

          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
             <div className="px-6 py-4 flex items-center justify-between hover:bg-gray-50 transition-colors cursor-default">
                <div className="flex items-center gap-3">
                   <div className="w-8 h-8 rounded-lg bg-gray-500 flex items-center justify-center text-white"><Key size={18}/></div>
                   <span className="font-medium text-gray-900">访问令牌</span>
                </div>
                <span className="text-gray-400 font-mono text-xs truncate max-w-[150px]">{user.token}</span>
             </div>
          </div>
       </div>
     </div>
   );
};

// 6. Door Terminal
const DoorTerminal = ({ room, onBack }: { room: MeetingRoom, onBack?: () => void }) => {
   const [status, setStatus] = useState<'IDLE' | 'SCANNING' | 'PROCESSING' | 'GRANTED' | 'DENIED'>('IDLE');
   const [message, setMessage] = useState('请注视摄像头');
   const [userName, setUserName] = useState('');
   const videoRef = useRef<HTMLVideoElement>(null);

   const startScan = async () => {
    setStatus('SCANNING'); setMessage('识别中...');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user' } });
      if (videoRef.current) videoRef.current.srcObject = stream;
      setTimeout(() => { handleProcess(stream); }, 1500);
    } catch (e) { setStatus('IDLE'); }
  };

  const handleProcess = async (stream: MediaStream) => {
    setStatus('PROCESSING'); setMessage('验证身份...');
    
    let imageBase64 = '';
    if (videoRef.current) {
        const canvas = document.createElement('canvas');
        canvas.width = videoRef.current.videoWidth;
        canvas.height = videoRef.current.videoHeight;
        const ctx = canvas.getContext('2d');
        if (ctx) {
            ctx.drawImage(videoRef.current, 0, 0);
            imageBase64 = canvas.toDataURL('image/jpeg', 0.8);
        }
    }

    stream.getTracks().forEach(track => track.stop());
    
    // Call API
    const res = await api.verifyFaceAccess('device_001', room.id, imageBase64);
    
    if (res.success && res.data && res.data.allowed) {
        // 只有 allowed 为 true 才开门
        setStatus('GRANTED'); 
        setUserName(res.data.userName || ''); 
        setMessage(res.data.message);
        setTimeout(() => { setStatus('IDLE'); setMessage('请注视摄像头'); }, 4000);
    } else {
        // 其他情况全部拒绝
        setStatus('DENIED'); 
        // 优先显示后端返回的具体错误信息 (例如 "人脸不匹配")
        setMessage(res.data?.message || (res as any).message || '验证失败');
        setTimeout(() => { setStatus('IDLE'); setMessage('请注视摄像头'); }, 3000);
    }
  };

   return (
     <div className="h-screen bg-black text-white flex flex-col items-center justify-center relative overflow-hidden font-sans">
       <div className={`absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-blue-500/20 rounded-full blur-[120px] transition-colors duration-700
         ${status === 'GRANTED' ? 'bg-green-500/20' : ''} ${status === 'DENIED' ? 'bg-red-500/20' : ''}
       `} />

        {onBack && (
            <button onClick={onBack} className="absolute top-8 left-8 p-3 rounded-full bg-white/10 text-white/50 hover:bg-white/20 hover:text-white transition-all z-50">
                <ChevronLeft size={24} />
            </button>
        )}

       <div className="z-10 text-center mb-12">
          <div className="text-xs font-medium text-gray-500 tracking-[0.4em] uppercase mb-4">Smart Access</div>
          <h1 className="text-5xl font-semibold tracking-tight">{room.name}</h1>
       </div>

       <div className="z-10 relative">
          <div className={`w-80 h-80 rounded-[3rem] overflow-hidden bg-gray-900 border-4 transition-all duration-500
             ${status === 'IDLE' ? 'border-gray-800' : ''}
             ${status === 'SCANNING' ? 'border-blue-500 shadow-[0_0_50px_rgba(59,130,246,0.3)]' : ''}
             ${status === 'GRANTED' ? 'border-green-500 shadow-[0_0_50px_rgba(34,197,94,0.3)] scale-105' : ''}
             ${status === 'DENIED' ? 'border-red-500 shadow-[0_0_50px_rgba(239,68,68,0.3)]' : ''}
          `}>
             {status === 'SCANNING' ? (
                <video ref={videoRef} autoPlay playsInline className="w-full h-full object-cover scale-x-[-1]" />
             ) : (
                <div className="w-full h-full flex flex-col items-center justify-center">
                   {status === 'GRANTED' && <Unlock size={80} className="text-green-500 mb-4" />}
                   {status === 'DENIED' && <Lock size={80} className="text-red-500 mb-4" />}
                   {status === 'IDLE' && <ScanFace size={80} className="text-gray-700" strokeWidth={1} />}
                   {status === 'PROCESSING' && <div className="w-16 h-16 border-4 border-white/20 border-t-white rounded-full animate-spin" />}
                </div>
             )}
          </div>
       </div>

       <div className="z-10 mt-12 h-20 text-center">
          <h2 className="text-3xl font-medium">{status === 'GRANTED' ? `欢迎, ${userName}` : message}</h2>
       </div>

       {status === 'IDLE' && (
         <button onClick={startScan} className="z-10 mt-8 px-12 py-4 bg-white/10 backdrop-blur-md border border-white/10 rounded-full font-medium hover:bg-white/20 transition-all active:scale-95">
            点击识别通行
         </button>
       )}
     </div>
   );
};

// 7. Admin Dashboard (已更新：集成可视化数据大屏)
const AdminDashboard = ({ user }: { user: User }) => {
  // ✅ 修改点1：增加 'stats' 状态
  const [subTab, setSubTab] = useState<'bookings' | 'users' | 'stats'>('stats'); // 默认进来看图表
  const [pendingUsers, setPendingUsers] = useState<User[]>([]);
  const [allUsers, setAllUsers] = useState<User[]>([]);
  const [allBookings, setAllBookings] = useState<Booking[]>([]);
  const [processingId, setProcessingId] = useState<string | null>(null);
  
  // --- ✅ 修改点2：数据统计计算逻辑 ---
  // 1. 会议室热度 (按房间统计预约数)
  const roomPopularityData = React.useMemo(() => {
      const counts: Record<string, number> = {};
      allBookings.forEach(b => {
          // 只统计有效预约 (排除被拒绝的)
          if (b.status !== 'CANCELLED') {
              counts[b.roomName] = (counts[b.roomName] || 0) + 1;
          }
      });
      return Object.keys(counts).map(name => ({ name, value: counts[name] }));
  }, [allBookings]);

  // 2. 活跃用户 (Top 5 预约狂魔)
  const activeUserData = React.useMemo(() => {
      const counts: Record<string, number> = {};
      const userMap = new Map(allUsers.map(u => [u.id, u.name]));

      allBookings.forEach(b => {
          const userName = userMap.get(b.userId) || (b as any).userName || '未知';
          counts[userName] = (counts[userName] || 0) + 1;
      });
      return Object.entries(counts)
          .sort((a, b) => b[1] - a[1]) // 降序排序
          .slice(0, 5) // 取前5名
          .map(([name, value]) => ({ name, value }));
  }, [allBookings, allUsers]);

  // 3. 预约状态分布
  const statusData = React.useMemo(() => {
      const counts = { CONFIRMED: 0, PENDING: 0, CANCELLED: 0, CHECKED_IN: 0, COMPLETED: 0 };
      allBookings.forEach(b => {
          // @ts-ignore
          if (counts[b.status] !== undefined) counts[b.status]++;
      });
      return [
          { name: '使用中/已签到', value: counts.CHECKED_IN },
          { name: '已批准', value: counts.CONFIRMED },
          { name: '待审核', value: counts.PENDING },
          { name: '已取消/违约', value: counts.CANCELLED },
      ].filter(item => item.value > 0); // 只显示有数据的
  }, [allBookings]);
  // -------------------------------------

  useEffect(() => { 
    if (!api.admin) {
        console.error("api.admin 未定义");
        return;
    }
    // 无论切哪个tab，先把所有数据拉回来以便统计
    const loadAll = async () => {
        const [pUsers, aUsers, aBookings] = await Promise.all([
            api.admin.getPendingUsers(),
            api.admin.getAllUsers(),
            api.admin.getAllBookings()
        ]);
        if (pUsers.data) setPendingUsers(pUsers.data);
        if (aUsers.data) setAllUsers(aUsers.data);
        if (aBookings.data) setAllBookings(aBookings.data);
    };
    loadAll();
  }, [subTab]); // 每次切换tab刷新一次数据
  
  const handleApprove = async (id: string, ok: boolean) => { 
      await api.admin.approveUser(id, ok); 
      // 刷新列表
      const res = await api.admin.getPendingUsers();
      if(res.data) setPendingUsers(res.data);
  };

  const handleBookingAction = async (id: string, action: 'CONFIRMED' | 'CANCELLED') => {
    if (processingId) return;
    if (action === 'CANCELLED' && !window.confirm('确定要拒绝或撤销此预约吗？')) return;
    setProcessingId(id);
    try {
        await api.admin.updateBookingStatus(id, action);
        const res = await api.admin.getAllBookings();
        if (res.data) setAllBookings([...res.data]);
    } catch (e) { alert('操作失败'); } 
    finally { setProcessingId(null); }
  };

  return (
    <div className="animate-in fade-in space-y-8">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900 tracking-tight">控制中心</h1>
        <div className="bg-white/50 backdrop-blur p-1 rounded-xl flex border border-gray-200/50">
           {/* ✅ 修改点3：增加数据概览按钮 */}
           <button 
               onClick={() => setSubTab('stats')}
               className={`px-6 py-2 rounded-lg text-sm font-bold transition-all ${subTab === 'stats' ? 'bg-white shadow-sm text-blue-600' : 'text-gray-500 hover:text-gray-700'}`}
           >
               数据概览
           </button>
           <button 
               onClick={() => setSubTab('bookings')}
               className={`px-6 py-2 rounded-lg text-sm font-bold transition-all ${subTab === 'bookings' ? 'bg-white shadow-sm text-gray-900' : 'text-gray-500 hover:text-gray-700'}`}
           >
               预约详情
           </button>
           <button 
               onClick={() => setSubTab('users')}
               className={`px-6 py-2 rounded-lg text-sm font-bold transition-all ${subTab === 'users' ? 'bg-white shadow-sm text-gray-900' : 'text-gray-500 hover:text-gray-700'}`}
           >
               用户管理
           </button>
        </div>
      </div>

      <div className="bg-white/60 backdrop-blur-xl rounded-[2rem] border border-white/50 shadow-sm p-8 min-h-[500px]">
         
         {/* ✅ 修改点4：渲染图表区域 */}
         {subTab === 'stats' && (
             <div className="space-y-8 animate-in zoom-in duration-300">
                 {/* 顶部卡片 */}
                 <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                     <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-sm">
                         <div className="text-gray-500 text-sm font-medium mb-1">总预约数</div>
                         <div className="text-3xl font-bold text-gray-900">{allBookings.length}</div>
                     </div>
                     <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-sm">
                         <div className="text-gray-500 text-sm font-medium mb-1">注册用户</div>
                         <div className="text-3xl font-bold text-blue-600">{allUsers.length}</div>
                     </div>
                     <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-sm">
                         <div className="text-gray-500 text-sm font-medium mb-1">待审核申请</div>
                         <div className="text-3xl font-bold text-orange-500">{pendingUsers.length}</div>
                     </div>
                 </div>

                 {/* 图表区域 */}
                 <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                     {/* 1. 会议室热度柱状图 */}
                     <div className="bg-white p-6 rounded-3xl border border-gray-100 shadow-sm">
                         <h3 className="text-lg font-bold text-gray-800 mb-6">🔥 会议室预约热度</h3>
                         <div className="h-64">
                             <ResponsiveContainer width="100%" height="100%">
                                 <BarChart data={roomPopularityData}>
                                     <CartesianGrid strokeDasharray="3 3" vertical={false} />
                                     <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{fontSize: 12}} />
                                     <YAxis axisLine={false} tickLine={false} />
                                     <Tooltip cursor={{fill: '#f3f4f6'}} contentStyle={{borderRadius: '12px', border: 'none', boxShadow: '0 4px 12px rgba(0,0,0,0.1)'}} />
                                     <Bar dataKey="value" fill="#3b82f6" radius={[6, 6, 0, 0]} barSize={40} />
                                 </BarChart>
                             </ResponsiveContainer>
                         </div>
                     </div>

                     {/* 2. 状态分布饼图 */}
                     <div className="bg-white p-6 rounded-3xl border border-gray-100 shadow-sm">
                         <h3 className="text-lg font-bold text-gray-800 mb-6">📊 预约状态分布</h3>
                         <div className="h-64 flex items-center justify-center">
                             <ResponsiveContainer width="100%" height="100%">
                                 <PieChart>
                                     <Pie
                                         data={statusData}
                                         cx="50%"
                                         cy="50%"
                                         innerRadius={60}
                                         outerRadius={80}
                                         paddingAngle={5}
                                         dataKey="value"
                                     >
                                         {statusData.map((entry, index) => (
                                             <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                         ))}
                                     </Pie>
                                     <Tooltip />
                                     <Legend verticalAlign="bottom" height={36}/>
                                 </PieChart>
                             </ResponsiveContainer>
                         </div>
                     </div>

                     {/* 3. 活跃用户排行榜 */}
                     <div className="bg-white p-6 rounded-3xl border border-gray-100 shadow-sm lg:col-span-2">
                         <h3 className="text-lg font-bold text-gray-800 mb-6">🏆 活跃用户 Top 5</h3>
                         <div className="h-64">
                             <ResponsiveContainer width="100%" height="100%">
                                 <BarChart data={activeUserData} layout="vertical" margin={{left: 20}}>
                                     <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} />
                                     <XAxis type="number" hide />
                                     <YAxis dataKey="name" type="category" width={80} axisLine={false} tickLine={false} />
                                     <Tooltip cursor={{fill: '#f3f4f6'}} />
                                     <Bar dataKey="value" fill="#8b5cf6" radius={[0, 6, 6, 0]} barSize={20} label={{ position: 'right', fill: '#666' }} />
                                 </BarChart>
                             </ResponsiveContainer>
                         </div>
                     </div>
                 </div>
             </div>
         )}

         {/* 原有的预约列表 */}
         {subTab === 'bookings' && (
           <div className="overflow-x-auto animate-in fade-in">
             <table className="w-full text-left border-collapse">
               <thead>
                 <tr className="border-b border-gray-200/50 text-gray-500 text-sm">
                   <th className="py-4 px-4 font-semibold">会议室</th>
                   <th className="py-4 px-4 font-semibold">用户</th>
                   <th className="py-4 px-4 font-semibold">日期</th>
                   <th className="py-4 px-4 font-semibold">时间段</th>
                   <th className="py-4 px-4 font-semibold">状态</th>
                   <th className="py-4 px-4 font-semibold">操作</th>
                 </tr>
               </thead>
               <tbody className="text-gray-700">
                 {allBookings.map(b => (
                   <tr key={b.id} className="border-b border-gray-100/50 hover:bg-white/50 transition-colors">
                     <td className="py-4 px-4 font-medium">{b.roomName}</td>
                     <td className="py-4 px-4 text-sm text-gray-500">{b.userId}</td>
                     <td className="py-4 px-4 text-sm">{b.date}</td>
                     <td className="py-4 px-4 font-mono text-sm text-blue-600">{b.startTime} - {b.endTime}</td>
                     <td className="py-4 px-4">
                       <span className={`px-3 py-1 rounded-full text-xs font-bold ${
                         b.status === 'CONFIRMED' ? 'bg-green-100 text-green-700' : 
                         b.status === 'CHECKED_IN' ? 'bg-blue-100 text-blue-700' : 
                         b.status === 'COMPLETED' ? 'bg-gray-100 text-gray-500' : 
                         b.status === 'CANCELLED' ? 'bg-gray-100 text-gray-400' : 
                         'bg-orange-100 text-orange-700'
                       }`}>
                         {b.status === 'CHECKED_IN' ? '使用中' : b.status}
                       </span>
                     </td>
                     <td className="py-4 px-4">
                       <div className="flex items-center gap-2">
                         {b.status === 'PENDING' && (
                           <>
                              <button onClick={() => handleBookingAction(b.id, 'CONFIRMED')} disabled={!!processingId} className="px-3 py-1.5 bg-green-600 text-white rounded-lg text-xs font-bold hover:bg-green-500 flex items-center gap-1">
                                  {processingId === b.id ? <Loader2 size={14} className="animate-spin"/> : <Check size={14} strokeWidth={3} />} 通过
                              </button>
                              <button onClick={() => handleBookingAction(b.id, 'CANCELLED')} disabled={!!processingId} className="px-3 py-1.5 bg-red-50 text-red-600 border border-red-100 rounded-lg text-xs font-bold hover:bg-red-100 flex items-center gap-1">
                                  <X size={14} strokeWidth={3} /> 拒绝
                              </button>
                           </>
                         )}
                         {(b.status === 'CONFIRMED' || b.status === 'CHECKED_IN') && (
                            <button onClick={() => handleBookingAction(b.id, 'CANCELLED')} disabled={!!processingId} className="px-3 py-1.5 bg-white text-gray-500 border border-gray-200 rounded-lg text-xs font-bold hover:bg-gray-50 hover:text-red-500 flex items-center gap-1">撤销</button>
                         )}
                       </div>
                     </td>
                   </tr>
                 ))}
               </tbody>
             </table>
           </div>
         )}

         {/* 原有的用户列表 */}
         {subTab === 'users' && (
           <div className="space-y-8 animate-in fade-in">
             {/* 待审核 */}
             {pendingUsers.length > 0 && (
               <div className="bg-orange-50/50 border border-orange-100 p-6 rounded-3xl">
                   <h3 className="text-lg font-bold text-orange-800 mb-4 flex items-center"><AlertCircle size={20} className="mr-2"/> 待审核用户</h3>
                   <div className="space-y-4">
                       {pendingUsers.map(u => (
                            <div key={u.id} className="bg-white p-4 rounded-2xl flex items-center justify-between shadow-sm border border-gray-100">
                               <div className="flex items-center gap-4">
                                  <div className="w-10 h-10 rounded-full bg-blue-50 text-blue-600 flex items-center justify-center font-bold">{u.name[0]}</div>
                                  <div><div className="font-bold text-gray-900">{u.name}</div><div className="text-xs text-gray-500">{u.department}</div></div>
                               </div>
                               <div className="flex gap-2">
                                  <button onClick={() => handleApprove(u.id, false)} className="px-4 py-2 text-red-500 bg-red-50 rounded-xl text-xs font-bold hover:bg-red-100">拒绝</button>
                                  <button onClick={() => handleApprove(u.id, true)} className="px-4 py-2 text-white bg-blue-600 rounded-xl text-xs font-bold hover:bg-blue-500 shadow-lg shadow-blue-500/20">通过</button>
                               </div>
                            </div>
                       ))}
                   </div>
               </div>
             )}
             {/* 所有用户 */}
             <div className="bg-white rounded-2xl border border-gray-100 overflow-hidden shadow-sm">
                   <table className="w-full text-left">
                       <thead className="bg-gray-50/50 text-gray-500 text-xs uppercase font-semibold">
                           <tr><th className="px-6 py-4">用户</th><th className="px-6 py-4">角色</th><th className="px-6 py-4">部门</th><th className="px-6 py-4">状态</th><th className="px-6 py-4">违约次数</th><th className="px-6 py-4">面容ID</th></tr>
                       </thead>
                       <tbody className="divide-y divide-gray-100">
                           {allUsers.map(u => (
                               <tr key={u.id} className="hover:bg-gray-50/50 transition-colors">
                                   <td className="px-6 py-4"><div className="flex items-center gap-3"><div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center text-xs font-bold text-gray-500">{u.name[0]}</div><div><div className="font-medium text-gray-900">{u.name}</div></div></div></td>
                                   <td className="px-6 py-4 text-sm text-gray-600">{u.role === 'admin' ? '管理员' : '学生/教工'}</td>
                                   <td className="px-6 py-4 text-sm text-gray-600">{u.department || '-'}</td>
                                   <td className="px-6 py-4">{u.isApproved ? <span className="text-green-800 bg-green-100 px-2 py-0.5 rounded-full text-xs">已启用</span> : <span className="text-yellow-800 bg-yellow-100 px-2 py-0.5 rounded-full text-xs">待审核</span>}</td>
                                   <td className="px-6 py-4">{(u.violationCount || 0) > 0 ? <span className="text-red-600 font-bold bg-red-50 px-2 py-1 rounded-md">{u.violationCount} 次</span> : <span className="text-gray-400">0</span>}</td>
                                   <td className="px-6 py-4">{u.hasFaceRegistered ? <span className="text-green-600 text-xs font-bold">已录入</span> : <span className="text-gray-400 text-xs">未录入</span>}</td>
                               </tr>
                           ))}
                       </tbody>
                   </table>
             </div>
           </div>
         )}
      </div>
    </div>
  );
};

// 8. Device Selector Screen (自动刷新 + 过期过滤版)
const TerminalSelectionScreen = ({ onSelect, onBack }: { onSelect: (room: MeetingRoom) => void, onBack: () => void }) => {
  const [activeRooms, setActiveRooms] = useState<{room: MeetingRoom, booking: Booking, userName: string}[]>([]);
  const [loading, setLoading] = useState(true);
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date());

  // 核心数据获取函数
  const fetchData = async () => {
     try {
         // 1. 并行获取数据，提高速度
         const [roomsRes, bookingsRes, usersRes] = await Promise.all([
             api.getRooms(),
             api.admin.getAllBookings(),
             api.admin.getAllUsers()
         ]);

         const rooms = roomsRes.data || [];
         const bookings = bookingsRes.data || [];
         const users = usersRes.data || [];

         // 2. 构建映射表
         const roomMap = new Map<string, MeetingRoom>();
         rooms.forEach(r => roomMap.set(r.id, r));

         const userMap = new Map<string, string>();
         users.forEach(u => userMap.set(u.id, u.name));

         const activeList: {room: MeetingRoom, booking: Booking, userName: string}[] = [];
         
         // 3. 获取当前时间对象
         const now = new Date();

         // 4. 筛选逻辑：必须是已确认 + 尚未结束
         let validBookings = bookings.filter(b => {
             // A. 状态必须是已确认
             if (b.status !== 'CONFIRMED') return false;

             // B. 时间必须未过期 (结束时间 > 当前时间)
             // 解析 b.date (YYYY-MM-DD) 和 b.endTime (HH:mm)
             const [year, month, day] = b.date.split('-').map(Number);
             const [endHour, endMinute] = b.endTime.split(':').map(Number);
             
             // 创建预约结束的 Date 对象
             // 注意：Month 是 0-11
             const bookingEndTime = new Date(year, month - 1, day, endHour, endMinute);

             // 如果预约结束时间在当前时间之后，说明会议还没结束（或者还没开始），需要显示
             return bookingEndTime > now;
         });

         // 5. 排序：优先显示正在进行或最近即将开始的
         validBookings.sort((a, b) => {
             const dateA = a.date + a.startTime;
             const dateB = b.date + b.startTime;
             return dateA.localeCompare(dateB);
         });

         // 6. 去重：每个会议室只显示“当前”或“下一场”最近的预约
         const uniqueRoomIds = Array.from(new Set(validBookings.map(b => b.roomId)));
         
         uniqueRoomIds.forEach(roomId => {
            const room = roomMap.get(roomId);
            const booking = validBookings.find(b => b.roomId === roomId);
            
            if (room && booking) {
               const userName = userMap.get(booking.userId) || `用户ID:${booking.userId}`;
               activeList.push({ room, booking, userName });
            }
         });

         setActiveRooms(activeList);
         setLastUpdated(new Date());
         setLoading(false);

     } catch (error) {
         console.error("刷新终端数据失败:", error);
         setLoading(false);
     }
  };

  // 设置自动刷新定时器
  useEffect(() => {
    fetchData(); // 首次立即加载

    const intervalId = setInterval(() => {
        fetchData(); // 每 30 秒刷新一次
    }, 30000);

    return () => clearInterval(intervalId); // 组件卸载时清除定时器
  }, []);

  if (loading) return (
     <div className="min-h-screen bg-gray-950 flex items-center justify-center text-white">
        <Loader2 className="animate-spin mr-2" /> 正在初始化终端网络...
     </div>
  );

  return (
    <div className="min-h-screen bg-gray-950 text-white p-8 animate-in fade-in">
       <div className="max-w-6xl mx-auto">
          <div className="flex items-center justify-between mb-12">
             <div>
                <button onClick={onBack} className="flex items-center text-gray-400 hover:text-white mb-4 transition-colors">
                   <ChevronLeft className="mr-2" size={20} /> 返回登录页
                </button>
                <h1 className="text-3xl font-bold tracking-tight">终端模拟器</h1>
                <p className="text-gray-400 mt-2">实时显示已激活的会议室终端 (每30秒自动刷新)</p>
             </div>
             <div className="flex flex-col items-end gap-2">
                 <div className="bg-green-900/30 px-4 py-2 rounded-lg text-xs font-mono text-green-400 border border-green-800 flex items-center animate-pulse">
                    <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
                    SYSTEM ONLINE
                 </div>
                 <div className="text-[10px] text-gray-600 font-mono">
                    Last Update: {lastUpdated.toLocaleTimeString()}
                 </div>
             </div>
          </div>

          {activeRooms.length === 0 ? (
             <div className="flex flex-col items-center justify-center py-20 bg-gray-900/50 rounded-3xl border border-gray-800 border-dashed">
                <Monitor size={48} className="text-gray-700 mb-4" />
                <h3 className="text-xl font-bold text-gray-500">无活动终端</h3>
                <p className="text-gray-600 mt-2">当前没有正在进行或即将开始的有效预约。</p>
                <p className="text-gray-600 text-sm">(已过期的会议会自动从列表中移除)</p>
             </div>
          ) : (
             <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {activeRooms.map(({ room, booking, userName }) => (
                   <div 
                     key={room.id}
                     onClick={() => onSelect(room)}
                     className="bg-gray-900 border border-gray-800 hover:border-blue-500/50 hover:bg-gray-800/50 hover:-translate-y-1 transition-all duration-300 p-6 rounded-2xl cursor-pointer group relative overflow-hidden"
                   >
                      <div className="absolute top-0 right-0 p-4 opacity-50 group-hover:opacity-100 transition-opacity">
                         <Play size={24} className="text-blue-500" fill="currentColor" />
                      </div>
                      
                      <div className="flex items-center gap-4 mb-6">
                         <div className="w-12 h-12 bg-gray-800 rounded-xl flex items-center justify-center">
                            <Monitor size={20} className="text-gray-400" />
                         </div>
                         <div>
                            <h3 className="font-bold text-lg leading-tight">{room.name}</h3>
                            <div className="text-xs text-gray-500 mt-1">{room.location}</div>
                         </div>
                      </div>

                      <div className="space-y-3">
                         <div className="bg-black/40 rounded-lg p-3 border border-gray-800/50">
                            <div className="text-[10px] uppercase text-gray-500 font-bold mb-1">Current Session</div>
                            <div className="flex justify-between items-center">
                               <span className="text-sm font-medium text-gray-300">{booking.date}</span>
                               <span className="text-sm font-bold text-blue-400 font-mono">{booking.startTime} - {booking.endTime}</span>
                            </div>
                         </div>
                         <div className="flex items-center justify-between text-xs pt-2 border-t border-gray-800/50">
                            <div className="flex items-center text-gray-400">
                               <UserCircle size={14} className="mr-1.5" />
                               <span>预约人: <span className="text-white font-semibold">{userName}</span></span>
                            </div>
                            <span className="px-2 py-1 rounded-md border border-green-900 bg-green-900/20 text-green-400 font-bold text-[10px] tracking-wider">
                               ACTIVE
                            </span>
                         </div>
                      </div>
                   </div>
                ))}
             </div>
          )}
       </div>
    </div>
  );
};

// --- MAIN APP ---

const App: React.FC = () => {
  const [role, setRole] = useState<'student' | 'admin' | 'device' | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [activeTab, setActiveTab] = useState('home');
  const [rooms, setRooms] = useState<MeetingRoom[]>([]);
  const [loading, setLoading] = useState(false);
  
  const [selectedRoom, setSelectedRoom] = useState<MeetingRoom | null>(null);
  const [showBookingForm, setShowBookingForm] = useState(false);
  const [showSuccessToast, setShowSuccessToast] = useState(false);

  // Device Simulation State
  const [isSelectingDevice, setIsSelectingDevice] = useState(false);
  const [deviceRoom, setDeviceRoom] = useState<MeetingRoom | null>(null);

  // Login State
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loginError, setLoginError] = useState('');
  // 新增：注册模式状态
  const [isRegisterMode, setIsRegisterMode] = useState(false);

  // --- Handlers ---
  
  const handleCredentialLogin = async () => {
    if (!username || !password) {
        setLoginError('请输入账号和密码');
        return;
    }
    setLoading(true);
    setLoginError('');

    try {
        if (isRegisterMode) {
             // 注册逻辑
             if (!api.register) {
                 setLoginError("注册功能尚未在 api.ts 中定义，请检查文件");
                 setLoading(false);
                 return;
             }
             const res = await api.register(username, password);
             if (res.success) {
                 alert('注册成功！请等待管理员审核后登录。');
                 setIsRegisterMode(false); // 切回登录
                 setLoginError('');
             } else {
                 setLoginError(res.message || '注册失败');
             }
        } else {
             // 登录逻辑
             const res = await api.loginWithCredentials(username, password);
             if (res.success && res.data) {
                 setUser(res.data);
                 setRole(res.data.role === 'admin' ? 'admin' : 'student'); 
                 api.getRooms(res.data.token).then(rx => rx.data && setRooms(rx.data));
             } else {
                 setLoginError(res.message || '登录失败');
             }
        }
    } catch(e) {
        setLoginError('网络请求失败');
    }
    setLoading(false);
  };

  const handleLogout = () => { 
    setUser(null); 
    setRole(null); 
    setActiveTab('home'); 
    setShowBookingForm(false); 
    setUsername('');
    setPassword('');
    setLoginError('');
    setIsSelectingDevice(false);
    setDeviceRoom(null);
  };

  const handleBookingSuccess = () => {
    setShowBookingForm(false); setSelectedRoom(null); setShowSuccessToast(true);
    setTimeout(() => setShowSuccessToast(false), 3000); setActiveTab('bookings'); 
  };

  // --- Render ---

  // 1. Device Selection Screen
  if (isSelectingDevice && !deviceRoom) {
      return <TerminalSelectionScreen 
              onSelect={(room) => { setDeviceRoom(room); setRole('device'); }} 
              onBack={() => setIsSelectingDevice(false)} 
             />;
  }

  // 2. Login / Register Screen
  if (!role && !isSelectingDevice) {
      return (
        <div className="min-h-screen bg-white relative overflow-hidden flex items-center justify-center font-sans">
          <div className="absolute top-[-10%] left-[-10%] w-[800px] h-[800px] bg-purple-300/30 rounded-full blur-[120px] mix-blend-multiply animate-[pulse_10s_infinite]" />
          <div className="absolute bottom-[-10%] right-[-10%] w-[800px] h-[800px] bg-blue-300/30 rounded-full blur-[120px] mix-blend-multiply animate-[pulse_8s_infinite]" />
          
          <div className="z-10 w-full max-w-4xl grid grid-cols-1 md:grid-cols-2 gap-12 p-8">
             <div className="flex flex-col justify-center space-y-6">
                <div className="w-16 h-16 bg-gradient-to-tr from-blue-500 to-cyan-400 rounded-3xl shadow-xl shadow-blue-500/30 flex items-center justify-center text-white mb-6">
                   <ScanFace size={32} strokeWidth={2} />
                </div>
                <h1 className="text-5xl font-bold text-gray-900 tracking-tight leading-tight">
                  空间，<br/>
                  <span className="text-blue-600">触手可及。</span>
                </h1>
                <p className="text-lg text-gray-500 font-medium">下一代智能会议室管理系统。<br/>无感通行，优雅预约。</p>
             </div>

             <div className="bg-white/60 backdrop-blur-2xl p-8 rounded-[2.5rem] shadow-[0_40px_100px_-20px_rgba(0,0,0,0.1)] border border-white/50">
                <h2 className="text-2xl font-bold text-gray-900 mb-6 tracking-tight">
                   {isRegisterMode ? '创建新账号' : '欢迎回来'}
                </h2>
                
                <div className="space-y-4 mb-6">
                   <div>
                     <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider mb-2">账号</label>
                     <div className="relative">
                        <UserCircle className="absolute left-4 top-3.5 text-gray-400" size={20} />
                        <input 
                          type="text" 
                          value={username}
                          onChange={e => setUsername(e.target.value)}
                          className="w-full bg-white border border-gray-200 rounded-xl py-3 pl-12 pr-4 font-medium text-gray-900 focus:outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 transition-all placeholder:text-gray-300"
                          placeholder="请输入用户名"
                        />
                     </div>
                   </div>
                   
                   <div>
                     <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider mb-2">密码</label>
                     <div className="relative">
                        <Key className="absolute left-4 top-3.5 text-gray-400" size={20} />
                        <input 
                          type="password" 
                          value={password}
                          onChange={e => setPassword(e.target.value)}
                          className="w-full bg-white border border-gray-200 rounded-xl py-3 pl-12 pr-4 font-medium text-gray-900 focus:outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 transition-all placeholder:text-gray-300"
                          placeholder="请输入密码"
                        />
                     </div>
                   </div>
                </div>

                {loginError && (
                   <div className="mb-4 p-3 bg-red-50 text-red-500 rounded-xl text-sm font-bold flex items-center animate-pulse">
                      <AlertCircle size={16} className="mr-2" />
                      {loginError}
                   </div>
                )}

                <button 
                  onClick={handleCredentialLogin}
                  disabled={loading}
                  className="w-full py-4 bg-blue-600 hover:bg-blue-500 text-white rounded-2xl font-bold text-lg shadow-lg shadow-blue-500/30 transition-all hover:-translate-y-0.5 active:scale-95 mb-4 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading ? '处理中...' : (isRegisterMode ? '立即注册' : '立即登录')}
                </button>

                {/* 切换注册/登录的按钮 */}
                <div className="text-center mb-6">
                    <button 
                        onClick={() => {
                            setIsRegisterMode(!isRegisterMode);
                            setLoginError('');
                        }}
                        className="text-sm text-blue-600 font-bold hover:underline"
                    >
                        {isRegisterMode 
                            ? '已有账号？去登录' 
                            : '没有账号？点击注册'}
                    </button>
                </div>

                <div className="relative flex py-2 items-center mb-6">
                    <div className="grow border-t border-gray-200"></div>
                    <span className="shrink-0 mx-4 text-gray-400 text-xs font-semibold uppercase">或</span>
                    <div className="grow border-t border-gray-200"></div>
                </div>

                <div className="flex justify-center">
                    <button onClick={() => setIsSelectingDevice(true)} className="w-full py-3 bg-white hover:bg-gray-50 text-gray-600 border border-gray-200 rounded-xl font-bold text-sm transition-all flex items-center justify-center shadow-sm">
                       <Monitor size={18} className="mr-2" />
                       终端模拟 (免登录)
                    </button>
                </div>
             </div>
          </div>
        </div>
      );
  }

  if (loading) return (
      <div className="flex h-screen items-center justify-center bg-[#F2F2F7]">
         <div className="w-12 h-12 border-4 border-gray-200 border-t-blue-600 rounded-full animate-spin"></div>
      </div>
  );

  // Active Device Terminal
  if (role === 'device' && deviceRoom) return <DoorTerminal room={deviceRoom} onBack={() => { setRole(null); setDeviceRoom(null); setIsSelectingDevice(true); }} />;

  if (showBookingForm && selectedRoom && user) {
    return (
      <Layout activeTab={activeTab} onTabChange={setActiveTab} userRole={role} onLogout={handleLogout} userName={user.name}>
        <BookingForm 
          room={selectedRoom} 
          user={user} 
          onBack={() => setShowBookingForm(false)} 
          onSuccess={handleBookingSuccess}
          onRequireFace={() => { alert('需先完成人脸录入'); setShowBookingForm(false); setActiveTab('face'); }}
        />
      </Layout>
    );
  }

  // Router
  let content;
  switch (activeTab) {
    case 'home': content = <RoomList rooms={rooms} onBookClick={(r) => { setSelectedRoom(r); setShowBookingForm(true); }} />; break;
    case 'my_bookings': content = user && <MyBookingsList user={user} />; break;
    case 'bookings': content = user && <UserInfo user={user} />; break;
    case 'face': content = user && <FaceCapture user={user} onSuccess={() => setUser({...user, hasFaceRegistered: true})} />; break;
    case 'admin': content = user && <AdminDashboard user={user} />; break;
    default: content = <RoomList rooms={rooms} onBookClick={(r) => { setSelectedRoom(r); setShowBookingForm(true); }} />;
  }

  return (
    <Layout activeTab={activeTab} onTabChange={setActiveTab} userRole={role} onLogout={handleLogout} userName={user.name}>
      {content}

      {/* Success Toast */}
      {showSuccessToast && (
        <div className="fixed bottom-4 right-4 bg-green-500 text-white rounded-lg py-2 px-4 shadow-lg animate-in fade-in slide-in-from-bottom-10">
          操作成功！
        </div>
      )}
    </Layout>
  );
};

export default App;
