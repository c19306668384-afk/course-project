<template>
  <div class="login-container">
    <!-- 背景层：动态网格 + 极光 + 粒子 -->
    <div class="background-animation">
      <div class="grid-background"></div>
      <div class="aurora aurora-1"></div>
      <div class="aurora aurora-2"></div>
      <div class="particles">
        <span v-for="n in 40" :key="n" class="particle" :style="{ '--n': n }"></span>
      </div>
    </div>

    <!-- 居中：玻璃拟态登录卡片 -->
    <section class="panel-center">
      <div class="glass-card">
        <div class="card-glow"></div>
        <header class="brand">
          <div class="brand-logo">
            <svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
              <defs>
                <radialGradient id="g1" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stop-color="#00d4ff" />
                  <stop offset="100%" stop-color="transparent" />
                </radialGradient>
              </defs>
              <circle cx="50" cy="50" r="36" fill="url(#g1)" opacity="0.35" />
              <circle cx="50" cy="50" r="28" fill="none" stroke="currentColor" stroke-width="2" opacity=".35" />
              <circle cx="50" cy="50" r="18" fill="none" stroke="currentColor" stroke-width="2" opacity=".8" />
              <circle cx="50" cy="50" r="6" fill="currentColor" />
            </svg>
          </div>
          <div class="brand-title">
            <h1>数据可视化大屏</h1>
            <p>智能分析平台 · Real‑time Intelligence</p>
          </div>
        </header>

        <form class="login-form" @submit.prevent="handleLogin">
          <!-- 用户名 -->
          <div class="form-item">
            <label class="label">用户名</label>
            <div class="input-wrapper has-icon" :class="{ focus: focusedField === 'username' }">
              <span class="left-icon" aria-hidden>
                <svg viewBox="0 0 24 24"><path fill="currentColor" d="M12 12a5 5 0 1 0-5-5a5 5 0 0 0 5 5Zm0 2c-4.418 0-8 2.239-8 5v1h16v-1c0-2.761-3.582-5-8-5Z"/></svg>
              </span>
              <input
                id="username"
                v-model.trim="username"
                type="text"
                placeholder="请输入用户名"
                @focus="focusedField = 'username'"
                @blur="focusedField = null"
                autocomplete="username"
              />
              <span class="focus-border"></span>
            </div>
          </div>

          <!-- 密码 -->
          <div class="form-item">
            <label class="label">密码</label>
            <div class="input-wrapper has-icon" :class="{ focus: focusedField === 'password' }">
              <span class="left-icon" aria-hidden>
                <svg viewBox="0 0 24 24"><path fill="currentColor" d="M17 8V7a5 5 0 1 0-10 0v1H5v13h14V8h-2Zm-8 0V7a3 3 0 1 1 6 0v1H9Zm3 5a2 2 0 1 1 0 4a2 2 0 0 1 0-4Z"/></svg>
              </span>
              <input
                id="password"
                :type="showPassword ? 'text' : 'password'"
                v-model.trim="password"
                placeholder="请输入密码"
                @focus="focusedField = 'password'"
                @blur="focusedField = null"
                autocomplete="current-password"
              />
              <button type="button" class="right-icon" @click="showPassword = !showPassword" :aria-label="showPassword ? '隐藏密码' : '显示密码'">
                <svg v-if="!showPassword" viewBox="0 0 24 24"><path fill="currentColor" d="M12 5c-7 0-10 7-10 7s3 7 10 7s10-7 10-7s-3-7-10-7Zm0 12a5 5 0 1 1 0-10a5 5 0 0 1 0 10Z"/></svg>
                <svg v-else viewBox="0 0 24 24"><path fill="currentColor" d="m2 4l2-2l18 18l-2 2l-3.2-3.2A12.6 12.6 0 0 1 12 19C5 19 2 12 2 12a20.7 20.7 0 0 1 6.3-6.58L2 4Zm8.9 8.9l-3.8-3.8A5 5 0 0 0 12 7a5 5 0 0 1 5 5a5 5 0 0 1-3.1 4.6l-3-3Z"/></svg>
              </button>
              <span class="focus-border"></span>
            </div>
          </div>

          <!-- 选项行 -->
          <div class="options-row">
            <label class="switch">
              <input type="checkbox" v-model="rememberMe"/>
              <span class="track"><span class="thumb"></span></span>
              <span class="txt">记住我</span>
            </label>
            <a class="link" href="#">忘记密码？</a>
          </div>

          <!-- 接口操作按钮：注册/修改密码/注销 -->
          <div class="api-actions">
            <button type="button" class="ghost-btn" :disabled="apiLoading || !username || password.length < 6" @click="registerUser">
              {{ apiLoading && apiAction==='register' ? '处理中…' : '注册' }}
            </button>
            <button type="button" class="ghost-btn" :disabled="apiLoading || !username || password.length < 6" @click="updatePassword">
              {{ apiLoading && apiAction==='update' ? '处理中…' : '修改密码' }}
            </button>
            <button type="button" class="ghost-btn danger" :disabled="apiLoading || !username" @click="deleteUser">
              {{ apiLoading && apiAction==='delete' ? '处理中…' : '注销' }}
            </button>
          </div>

          <!-- 登录按钮 -->
          <button class="submit-btn" type="submit" :disabled="isSubmitting || !canSubmit">
            <span class="btn-bg"></span>
            <span class="btn-text" v-if="!isSubmitting">进入大屏</span>
            <span class="btn-text" v-else>
              <span class="spinner"></span> 登录中…
            </span>
          </button>
        </form>

        <footer class="copyright">
          <span>© 2025 智能数据分析平台</span>
          <span class="sep">•</span>
          <span>版本 1.0</span>
        </footer>
      </div>
    </section>
  </div>
</template>

<script>
import { ref, computed } from 'vue'

export default {
  name: 'Login',
  emits: ['login'],
  setup(_, { emit }) {
    const username = ref('')
    const password = ref('')
    const rememberMe = ref(true)
    const focusedField = ref(null)
    const showPassword = ref(false)
    const isSubmitting = ref(false)

    // API loading
    const apiLoading = ref(false)
    const apiAction = ref('') // 'register' | 'update' | 'delete'

    const canSubmit = computed(() => username.value.trim().length > 0 && password.value.trim().length >= 4)

    const handleLogin = async () => {
      if (!canSubmit.value || isSubmitting.value) return
      isSubmitting.value = true
      setTimeout(() => {
        emit('login')
        isSubmitting.value = false
        // 登录后不清空，便于后续操作；如需清空可解除注释
        // username.value = ''
        // password.value = ''
      }, 800)
    }

    const base = 'http://127.0.0.1:5000'
    const postJson = async (path, body) => {
      apiLoading.value = true
      try {
        const res = await fetch(`${base}${path}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body)
        })
        const data = await res.json().catch(() => ({}))
        if (!res.ok) throw new Error(data?.message || `HTTP ${res.status}`)
        return data
      } finally {
        apiLoading.value = false
        apiAction.value = ''
      }
    }

    // 注册
    const registerUser = async () => {
      if (!username.value || password.value.length < 6) {
        alert('请输入用户名，密码至少6位')
        return
      }
      apiAction.value = 'register'
      try {
        const data = await postJson('/api/user/add', {
          username: username.value,
          password: password.value
        })
        alert(data?.message || '用户添加成功')
      } catch (e) {
        alert('注册失败：' + (e.message || e))
      }
    }

    // 修改密码
    const updatePassword = async () => {
      if (!username.value || password.value.length < 6) {
        alert('请输入用户名，新密码至少6位')
        return
      }
      apiAction.value = 'update'
      try {
        const data = await postJson('/api/user/update', {
          username: username.value,
          password: password.value
        })
        alert(data?.message || '用户密码更新成功')
      } catch (e) {
        alert('修改失败：' + (e.message || e))
      }
    }

    // 注销（删除用户）
    const deleteUser = async () => {
      if (!username.value) { alert('请输入要注销的用户名'); return }
      if (!confirm(`确定要注销用户 “${username.value}” 吗？此操作不可恢复。`)) return
      apiAction.value = 'delete'
      try {
        const data = await postJson('/api/user/delete', { username: username.value })
        alert(data?.message || '用户删除成功')
      } catch (e) {
        alert('注销失败：' + (e.message || e))
      }
    }

    return {
      username,
      password,
      rememberMe,
      focusedField,
      showPassword,
      isSubmitting,
      canSubmit,
      handleLogin,
      // api
      apiLoading,
      apiAction,
      registerUser,
      updatePassword,
      deleteUser
    }
  }
}
</script>

<style scoped>
/************ 布局 ************/
.login-container {
  position: relative;
  display: grid;
  place-items: center;
  grid-template-columns: 1fr;
  width: 100%;
  height: 100%;
  background: radial-gradient(1200px 800px at 80% 20%, rgba(0, 153, 255, .15), transparent 60%),
              radial-gradient(1000px 800px at 20% 80%, rgba(255, 0, 110, .12), transparent 60%),
              var(--dark-bg);
  overflow: hidden;
  padding: 56px 24px;
}

.panel-center { display: flex; align-items: center; justify-content: center; width: 100%; }

/************ 背景层 ************/
.background-animation{ position:absolute; inset:0; z-index:0; }
.grid-background{
  position:absolute; inset:0;
  background-image:
    linear-gradient(0deg, transparent 24%, rgba(0, 212, 255, 0.06) 25%, rgba(0, 212, 255, 0.06) 26%, transparent 27%, transparent 74%, rgba(0, 212, 255, 0.06) 75%, rgba(0, 212, 255, 0.06) 76%, transparent 77%),
    linear-gradient(90deg, transparent 24%, rgba(0, 212, 255, 0.06) 25%, rgba(0, 212, 255, 0.06) 26%, transparent 27%, transparent 74%, rgba(0, 212, 255, 0.06) 75%, rgba(0, 212, 255, 0.06) 76%, transparent 77%);
  background-size: 46px 46px;
  opacity: .5;
  animation: moveGrid 30s linear infinite;
}
@keyframes moveGrid { from{transform:translate(0,0)} to{transform:translate(46px,46px)} }

.aurora{ position:absolute; filter: blur(60px); opacity:.45; }
.aurora-1{ width:60vw; height:60vh; left:-10vw; top:-10vh; background: conic-gradient(from 180deg, #00d4ff, #0099ff, transparent 70%); animation: float 14s ease-in-out infinite; }
.aurora-2{ width:50vw; height:50vh; right:-10vw; bottom:-10vh; background: conic-gradient(from 0deg, #ff006e, #0099ff, transparent 65%); animation: float 18s ease-in-out infinite reverse; }
@keyframes float { 0%,100%{ transform:translateY(0)} 50%{ transform:translateY(-18px)} }

.particles{ position:absolute; inset:0; overflow:hidden; }
.particle{ position:absolute; width:2px; height:2px; background:rgba(255,255,255,.6); border-radius:50%; opacity:.6; animation: twinkle 3s linear infinite; }
.particle:nth-child(odd){ background:rgba(0,212,255,.9); }
@keyframes twinkle{ 0%,100%{opacity:.1} 50%{opacity:.9} }
/* 随机位置 */
.particle { --x: calc(100% * var(--n) / 40); }
.particles .particle { left: calc(2% + (96% - 4%) * (var(--n) / 40)); top: calc(2% + (96% - 4%) * (var(--n) / 40)); }

/************ 玻璃卡片 ************/
.glass-card{
  position: relative;
  width: 100%;
  max-width: 560px;
  padding: 28px 28px 22px;
  background: linear-gradient(180deg, rgba(15,21,53,.65), rgba(15,21,53,.35));
  border: 1px solid rgba(0,212,255,.25);
  border-radius: 16px;
  box-shadow: 0 40px 120px rgba(0,0,0,.45), inset 0 0 0 1px rgba(255,255,255,.03);
  backdrop-filter: blur(14px);
  overflow: hidden;
}
.card-glow{ position:absolute; inset:-1px; border-radius:16px; pointer-events:none; box-shadow: 0 0 60px rgba(0,212,255,.18); }

.brand{ display:flex; align-items:center; gap:16px; padding:4px 4px 14px; border-bottom:1px dashed rgba(0,212,255,.18); }
.brand-logo{ width:72px; height:72px; color:var(--primary-color); filter: drop-shadow(0 0 12px rgba(0,212,255,.35)); }
.brand-title h1{ font-size:26px; line-height:1.2; background: linear-gradient(135deg, var(--primary-color), #7dd3fc); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.brand-title p{ font-size:12px; color:var(--text-secondary); letter-spacing:.5px; }

/************ 表单 ************/
.login-form{ display:flex; flex-direction:column; gap:18px; padding-top:10px; }
.form-item .label{ display:block; font-size:12px; color:#8fb8ff; margin:0 0 8px 2px; letter-spacing:.5px; }
.input-wrapper{ position:relative; display:flex; align-items:center; background:rgba(10,14,39,.35); border:1px solid rgba(0,212,255,.18); border-radius:10px; padding:10px 12px; transition:border-color .2s, box-shadow .2s; }
.input-wrapper.focus{ border-color: var(--primary-color); box-shadow: 0 0 0 3px rgba(0,212,255,.12); }
.input-wrapper.has-icon input{ padding-left:38px; }
.input-wrapper .left-icon{ position:absolute; left:12px; width:18px; height:18px; color:#7dd3fc; opacity:.85; }
.input-wrapper .right-icon{ position:absolute; right:10px; width:28px; height:28px; display:grid; place-items:center; color:#9bdcff; background:transparent; border:none; cursor:pointer; opacity:.8; }
.input-wrapper input{ width:100%; background:transparent; background-color: transparent; border:none; outline:none; color:#fff; caret-color:#fff; font-size:14px; height:28px; appearance:none; -webkit-appearance:none; }
/* 覆盖浏览器自动填充/默认背景的白条 */
.input-wrapper input:-webkit-autofill,
.input-wrapper input:-webkit-autofill:hover,
.input-wrapper input:-webkit-autofill:focus{
  -webkit-text-fill-color:#fff !important;
  caret-color:#fff;
  -webkit-box-shadow: 0 0 0 1000px transparent inset !important;
  box-shadow: 0 0 0 1000px transparent inset !important;
  transition: background-color 9999s ease-in-out 0s !important;
}
.input-wrapper input::-ms-reveal,
.input-wrapper input::-ms-clear{ display:none; }
/* Firefox 自动填充 */
.input-wrapper input:-moz-autofill {
  box-shadow: 0 0 0 1000px transparent inset !important;
  -moz-text-fill-color: #fff !important;
  caret-color: #fff;
}
/* 兼容 Vue scoped + Chrome/Safari 自动填充，使用深度选择器 */
:deep(input:-webkit-autofill),
:deep(input:-webkit-autofill:hover),
:deep(input:-webkit-autofill:focus){
  -webkit-text-fill-color:#fff !important;
  caret-color:#fff;
  -webkit-box-shadow: 0 0 0 1000px transparent inset !important;
  box-shadow: 0 0 0 1000px transparent inset !important;
}

.focus-border{ position:absolute; left:0; bottom:0; height:2px; width:0; background:linear-gradient(90deg, var(--primary-color), var(--secondary-color)); transition: width .3s; }
.input-wrapper.focus .focus-border{ width:100%; }

.options-row{ display:flex; align-items:center; justify-content:space-between; gap:16px; margin-top:2px; }
.link{ color:#9bdcff; font-size:12px; text-decoration:none; transition:opacity .2s; opacity:.9; }
.link:hover{ opacity:1; }

/* API 操作按钮 */
.api-actions{ display:flex; gap:10px; flex-wrap:wrap; }
.ghost-btn{ padding:8px 12px; background:transparent; color:#8fb8ff; border:1px dashed rgba(0,212,255,.3); border-radius:10px; font-size:12px; letter-spacing:.5px; cursor:pointer; transition:all .2s; }
.ghost-btn:hover{ border-color: var(--primary-color); color: var(--primary-color); }
.ghost-btn[disabled]{ opacity:.6; cursor:not-allowed; }
.ghost-btn.danger{ color:#ff9aa2; border-color: rgba(255,154,162,.3); }
.ghost-btn.danger:hover{ color:#ff6b76; border-color: rgba(255,154,162,.6); }

/* button */
.submit-btn{ position:relative; display:inline-flex; align-items:center; justify-content:center; gap:10px; height:44px; border-radius:12px; border:1px solid rgba(0,212,255,.35); color:#001018; font-weight:700; letter-spacing:.5px; overflow:hidden; cursor:pointer; background:transparent; transition: transform .15s ease; }
.submit-btn:disabled{ opacity:.6; cursor:not-allowed; }
.submit-btn:hover{ transform: translateY(-1px); }
.btn-bg{ position:absolute; inset:0; background:linear-gradient(135deg, #00d4ff, #0099ff 50%, #00ff88); filter: drop-shadow(0 0 20px rgba(0,212,255,.5)); }
.btn-text{ position:relative; z-index:1; font-size:14px; color:#001018; }
.spinner{ display:inline-block; width:14px; height:14px; border:2px solid rgba(0,0,0,.25); border-top-color:#001018; border-radius:50%; animation: spin .8s linear infinite; vertical-align:-2px; margin-right:6px; }
@keyframes spin{ to{ transform:rotate(360deg) } }

/* 底部版权 */
.copyright{ margin-top:14px; display:flex; align-items:center; gap:8px; color:#7694c6; font-size:12px; opacity:.9; }
.copyright .sep{ opacity:.5; }

/************ 响应式 ************/
@media (max-width: 1024px) {
  .login-container {
    padding: 40px 20px;
  }

  .glass-card {
    padding: 24px 24px 18px;
    border-radius: 14px;
  }

  .brand {
    gap: 12px;
    padding: 4px 4px 12px;
  }

  .brand-logo {
    width: 64px;
    height: 64px;
  }

  .brand-title h1 {
    font-size: 22px;
  }

  .brand-title p {
    font-size: 11px;
  }

  .login-form {
    gap: 14px;
    padding-top: 8px;
  }

  .form-item .label {
    font-size: 11px;
    margin: 0 0 6px 2px;
  }

  .input-wrapper {
    padding: 8px 10px;
    border-radius: 8px;
  }

  .input-wrapper input {
    font-size: 13px;
    height: 24px;
  }

  .submit-btn {
    height: 40px;
    border-radius: 10px;
  }

  .btn-text {
    font-size: 13px;
  }

  .options-row {
    gap: 12px;
    margin-top: 0px;
  }

  .link {
    font-size: 11px;
  }

  .api-actions {
    gap: 8px;
  }

  .ghost-btn {
    padding: 6px 10px;
    font-size: 11px;
    border-radius: 8px;
  }

  .copyright {
    margin-top: 12px;
    font-size: 11px;
  }
}

@media (max-width: 768px) {
  .login-container {
    padding: 30px 16px;
  }

  .glass-card {
    padding: 20px 16px 16px;
    border-radius: 12px;
    max-width: 100%;
  }

  .brand {
    gap: 10px;
    padding: 2px 2px 10px;
  }

  .brand-logo {
    width: 56px;
    height: 56px;
  }

  .brand-title h1 {
    font-size: 18px;
    line-height: 1.1;
  }

  .brand-title p {
    font-size: 10px;
  }

  .login-form {
    gap: 12px;
    padding-top: 6px;
  }

  .form-item .label {
    font-size: 10px;
    margin: 0 0 5px 2px;
  }

  .input-wrapper {
    padding: 8px 10px;
    border-radius: 8px;
  }

  .input-wrapper .left-icon {
    width: 16px;
    height: 16px;
    left: 10px;
  }

  .input-wrapper .right-icon {
    width: 24px;
    height: 24px;
    right: 8px;
  }

  .input-wrapper input {
    font-size: 12px;
    height: 22px;
  }

  .focus-border {
    height: 1.5px;
  }

  .options-row {
    gap: 10px;
    margin-top: 0px;
    flex-wrap: wrap;
  }

  .link {
    font-size: 10px;
  }

  .submit-btn {
    height: 38px;
    border-radius: 10px;
    font-size: 13px;
  }

  .btn-text {
    font-size: 12px;
  }

  .spinner {
    width: 12px;
    height: 12px;
    border-width: 1.5px;
  }

  .api-actions {
    gap: 6px;
  }

  .ghost-btn {
    padding: 5px 8px;
    font-size: 10px;
    border-radius: 6px;
  }

  .copyright {
    margin-top: 10px;
    font-size: 10px;
    gap: 6px;
  }
}

@media (max-width: 480px) {
  .login-container {
    padding: 20px 12px;
  }

  .glass-card {
    padding: 16px 12px 12px;
    border-radius: 10px;
  }

  .brand {
    gap: 8px;
    padding: 2px 2px 8px;
    flex-direction: column;
    align-items: center;
    text-align: center;
  }

  .brand-logo {
    width: 48px;
    height: 48px;
  }

  .brand-title h1 {
    font-size: 16px;
  }

  .brand-title p {
    font-size: 9px;
  }

  .login-form {
    gap: 10px;
    padding-top: 4px;
  }

  .form-item .label {
    font-size: 9px;
    margin: 0 0 4px 2px;
  }

  .input-wrapper {
    padding: 6px 8px;
    border-radius: 6px;
  }

  .input-wrapper.has-icon input {
    padding-left: 32px;
  }

  .input-wrapper .left-icon {
    width: 14px;
    height: 14px;
    left: 8px;
  }

  .input-wrapper .right-icon {
    width: 20px;
    height: 20px;
    right: 6px;
  }

  .input-wrapper input {
    font-size: 11px;
    height: 20px;
  }

  .options-row {
    gap: 8px;
    margin-top: 0px;
    flex-direction: column;
    align-items: flex-start;
  }

  .link {
    font-size: 9px;
  }

  .submit-btn {
    height: 36px;
    border-radius: 8px;
    font-size: 12px;
    width: 100%;
  }

  .btn-text {
    font-size: 11px;
  }

  .spinner {
    width: 10px;
    height: 10px;
    border-width: 1px;
  }

  .api-actions {
    gap: 4px;
    width: 100%;
  }

  .ghost-btn {
    padding: 4px 6px;
    font-size: 9px;
    border-radius: 4px;
    flex: 1;
    min-width: 60px;
  }

  .copyright {
    margin-top: 8px;
    font-size: 9px;
    gap: 4px;
    flex-wrap: wrap;
  }

  .grid-background {
    background-size: 30px 30px;
  }

  .aurora-1, .aurora-2 {
    filter: blur(40px);
  }
}
</style>
