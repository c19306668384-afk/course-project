import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig(({ mode }) => {
  // 加载环境变量
  const env = loadEnv(mode, process.cwd(), '');

  console.log("--------------------------------------------------");
  console.log("✅ 成功加载 vite.config.js");
  console.log("🚀 准备启动端口: 3000");
  console.log("🔗 后端代理目标: http://127.0.0.1:5000");
  console.log("--------------------------------------------------");

  return {
    // 1. 服务器配置
    server: {
      port: 3000,        // 指定端口 3000
      strictPort: true,  // 若端口被占用则报错，不自动换端口
      host: '0.0.0.0',   // 允许局域网访问
      allowedHosts: true,
      proxy: {
        // 接口代理
        '/api': {
          target: 'http://127.0.0.1:5000',
          changeOrigin: true,
          secure: false,
        },
        // 图片资源代理
        '/static': {
          target: 'http://127.0.0.1:5000',
          changeOrigin: true,
          secure: false,
        }
      }
    },
    // 2. 插件配置
    plugins: [react()],
    // 3. 路径别名配置 (适配你的扁平目录结构)
    resolve: {
      alias: {
        '@': path.resolve(__dirname, '.'), // @ 指向根目录
      }
    },
    // 4. 定义环境变量防报错
    define: {
      'process.env': {}
    }
  };
});