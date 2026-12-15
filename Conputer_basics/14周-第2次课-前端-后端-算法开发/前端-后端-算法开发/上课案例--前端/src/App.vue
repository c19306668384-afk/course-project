<template>
  <div class="app-container">
    <Login v-if="!isLoggedIn" @login="handleLogin" />
    <Dashboard v-else @logout="handleLogout" />
  </div>
</template>

<script>
import { ref } from 'vue'
import Login from './components/Login.vue'
import Dashboard from './components/Dashboard.vue'

export default {
  components: {
    Login,
    Dashboard
  },
  setup() {
    const isLoggedIn = ref(false)

    const handleLogin = () => {
      isLoggedIn.value = true
    }

    const handleLogout = () => {
      isLoggedIn.value = false
    }

    return {
      isLoggedIn,
      handleLogin,
      handleLogout
    }
  }
}
</script>

<style scoped>
.app-container {
  width: 100%;
  height: 100vh;
  overflow: hidden;
}
</style>
