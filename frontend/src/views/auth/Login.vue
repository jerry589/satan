<template>
  <div class="login-page">
    <div class="login-container">
      <el-card class="login-card" shadow="never">
        <div class="login-split">
          <!-- 左侧展示区 -->
          <div class="login-left">
            <div class="brand-section">
              <div class="logo-wrapper">
                <el-icon class="logo-icon"><Lock /></el-icon>
              </div>
              <h1 class="brand-title">Satan 安全平台</h1>
              <p class="brand-subtitle">新一代渗透测试管理系统</p>
            </div>
            <div class="feature-list">
              <div class="feature-item">
                <el-icon><Monitor /></el-icon>
                <span>全方位资产收集</span>
              </div>
              <div class="feature-item">
                <el-icon><Aim /></el-icon>
                <span>自动化漏洞扫描</span>
              </div>
              <div class="feature-item">
                <el-icon><DataLine /></el-icon>
                <span>智能化风险分析</span>
              </div>
              <div class="feature-item">
                <el-icon><Document /></el-icon>
                <span>专业级报告生成</span>
              </div>
            </div>
            <div class="login-footer-left">
              &copy; 2026 Satan Security. All rights reserved.
            </div>
          </div>

          <!-- 右侧表单区 -->
          <div class="login-right">
            <div class="form-header">
              <h2 class="form-title">欢迎回来</h2>
              <p class="form-subtitle">请登录您的账户以继续</p>
            </div>

            <!-- 自定义 Tab 切换 -->
            <div class="custom-tabs">
              <div
                class="tab-item"
                :class="{ active: activeTab === 'login' }"
                @click="activeTab = 'login'"
              >
                登录
              </div>
              <div
                class="tab-item"
                :class="{ active: activeTab === 'register' }"
                @click="activeTab = 'register'"
              >
                注册
              </div>
              <div
                class="tab-indicator"
                :style="{
                  transform:
                    activeTab === 'login'
                      ? 'translateX(0)'
                      : 'translateX(100%)',
                }"
              ></div>
            </div>

            <div class="form-container">
              <transition :name="transitionName">
                <!-- 登录表单 -->
                <div
                  v-if="activeTab === 'login'"
                  key="login"
                  class="form-wrapper"
                >
                  <el-form
                    ref="loginFormRef"
                    :model="loginForm"
                    :rules="loginRules"
                    class="login-form"
                    size="large"
                    @keyup.enter="handleLogin"
                  >
                    <el-form-item prop="role">
                      <el-select
                        v-model="loginForm.role"
                        placeholder="选择您的身份"
                        style="width: 100%"
                        popper-class="professional-select-dropdown"
                      >
                        <el-option label="管理员" value="admin" />
                        <el-option label="收集员" value="collector" />
                        <el-option label="分析员" value="analyst" />
                      </el-select>
                    </el-form-item>

                    <el-form-item prop="username">
                      <el-input
                        v-model="loginForm.username"
                        placeholder="用户名或邮箱"
                        clearable
                      >
                        <template #prefix>
                          <el-icon><User /></el-icon>
                        </template>
                      </el-input>
                    </el-form-item>

                    <el-form-item prop="password">
                      <el-input
                        v-model="loginForm.password"
                        type="password"
                        placeholder="密码"
                        show-password
                        clearable
                      >
                        <template #prefix>
                          <el-icon><Lock /></el-icon>
                        </template>
                      </el-input>
                    </el-form-item>

                    <el-form-item>
                      <div class="login-options">
                        <el-checkbox v-model="loginForm.rememberMe">
                          记住我
                        </el-checkbox>
                        <el-link type="primary" :underline="false">
                          忘记密码？
                        </el-link>
                      </div>
                    </el-form-item>

                    <el-form-item>
                      <el-button
                        type="primary"
                        class="login-btn"
                        :loading="loginLoading"
                        @click="handleLogin"
                      >
                        {{ loginLoading ? "正在登录..." : "登 录" }}
                      </el-button>
                    </el-form-item>
                  </el-form>
                </div>

                <!-- 注册表单 -->
                <div
                  v-else-if="activeTab === 'register'"
                  key="register"
                  class="form-wrapper"
                >
                  <el-form
                    ref="registerFormRef"
                    :model="registerForm"
                    :rules="registerRules"
                    class="register-form"
                    size="large"
                  >
                    <el-form-item prop="username">
                      <el-input
                        v-model="registerForm.username"
                        placeholder="用户名"
                        clearable
                      >
                        <template #prefix>
                          <el-icon><User /></el-icon>
                        </template>
                      </el-input>
                    </el-form-item>

                    <el-form-item prop="email">
                      <el-input
                        v-model="registerForm.email"
                        placeholder="邮箱地址"
                        clearable
                      >
                        <template #prefix>
                          <el-icon><Message /></el-icon>
                        </template>
                      </el-input>
                    </el-form-item>

                    <el-form-item prop="password">
                      <el-input
                        v-model="registerForm.password"
                        type="password"
                        placeholder="设置密码"
                        show-password
                        clearable
                      >
                        <template #prefix>
                          <el-icon><Lock /></el-icon>
                        </template>
                      </el-input>
                    </el-form-item>

                    <el-form-item prop="confirmPassword">
                      <el-input
                        v-model="registerForm.confirmPassword"
                        type="password"
                        placeholder="确认密码"
                        show-password
                        clearable
                      >
                        <template #prefix>
                          <el-icon><Lock /></el-icon>
                        </template>
                      </el-input>
                    </el-form-item>

                    <el-form-item prop="role">
                      <el-select
                        v-model="registerForm.role"
                        placeholder="选择您的身份"
                        style="width: 100%"
                        popper-class="professional-select-dropdown"
                      >
                        <el-option label="收集员" value="collector" />
                        <el-option label="分析员" value="analyst" />
                      </el-select>
                    </el-form-item>

                    <el-form-item prop="agreement">
                      <el-checkbox v-model="registerForm.agreement">
                        我已阅读并同意
                        <el-link type="primary" :underline="false">
                          《用户协议》
                        </el-link>
                        和
                        <el-link type="primary" :underline="false">
                          《隐私政策》
                        </el-link>
                      </el-checkbox>
                    </el-form-item>

                    <el-form-item>
                      <el-button
                        type="primary"
                        class="register-btn"
                        :loading="registerLoading"
                        @click="handleRegister"
                      >
                        {{ registerLoading ? "正在注册..." : "立即注册" }}
                      </el-button>
                    </el-form-item>
                  </el-form>
                </div>
              </transition>
            </div>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useUserStore } from "@/stores/user";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  User,
  Lock,
  Message,
  Monitor,
  Aim,
  DataLine,
  Document,
} from "@element-plus/icons-vue";
import * as authService from "@/services/auth.js";

const router = useRouter();
const route = useRoute();

const userStore = useUserStore();

// 当前激活的标签
const activeTab = ref("login");
// 动画方向
const transitionName = ref("slide-left");

watch(activeTab, (newVal, oldVal) => {
  if (newVal === "register") {
    transitionName.value = "slide-left";
  } else {
    transitionName.value = "slide-right";
  }
});

// 加载状态
const loginLoading = ref(false);
const registerLoading = ref(false);

// 表单引用
const loginFormRef = ref();
const registerFormRef = ref();

// 登录表单数据
const loginForm = reactive({
  username: "",
  password: "",
  rememberMe: false,
  role: "collector",
});

// 注册表单数据
const registerForm = reactive({
  username: "",
  email: "",
  password: "",
  confirmPassword: "",
  role: "",
  agreement: false,
});

// 登录表单验证规则
const loginRules = {
  username: [
    { required: true, message: "请输入用户名或邮箱", trigger: "blur" },
  ],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }],
  role: [{ required: true, message: "请选择角色", trigger: "change" }],
};

// 注册表单验证规则
const registerRules = {
  username: [
    { required: true, message: "请输入用户名", trigger: "blur" },
    { min: 3, max: 20, message: "用户名长度为3-20个字符", trigger: "blur" },
  ],
  email: [
    { required: true, message: "请输入邮箱地址", trigger: "blur" },
    { type: "email", message: "请输入正确的邮箱地址", trigger: "blur" },
  ],
  password: [
    { required: true, message: "请输入密码", trigger: "blur" },
    { min: 8, message: "密码长度不能少于8位", trigger: "blur" },
    {
      validator: (rule, value, callback) => {
        const hasLetter = /[A-Za-z]/.test(value || "");
        const hasNumber = /\d/.test(value || "");
        if (!hasLetter || !hasNumber) {
          callback(new Error("密码至少包含字母和数字"));
        } else {
          callback();
        }
      },
      trigger: "blur",
    },
  ],
  confirmPassword: [
    { required: true, message: "请确认密码", trigger: "blur" },
    {
      validator: (rule, value, callback) => {
        if (value !== registerForm.password) {
          callback(new Error("两次输入的密码不一致"));
        } else {
          callback();
        }
      },
      trigger: "blur",
    },
  ],
  role: [{ required: true, message: "请选择角色", trigger: "change" }],
  agreement: [
    {
      validator: (rule, value, callback) => {
        if (!value) {
          callback(new Error("请阅读并同意用户协议和隐私政策"));
        } else {
          callback();
        }
      },
      trigger: "change",
    },
  ],
};

// 处理登录
const handleLogin = async () => {
  if (!loginFormRef.value || loginLoading.value) return;
  let loginSucceeded = false;

  try {
    // 先做必填校验（是否为空）
    const valid = await loginFormRef.value.validate();
    if (!valid) return;

    loginLoading.value = true;

    await authService.csrf();
    const res = await authService.login({
      username: loginForm.username,
      password: loginForm.password,
      role: loginForm.role,
      rememberMe: loginForm.rememberMe,
    });

    if (res && res.code === 0 && res.data && res.data.token) {
      const { token, refreshToken, user } = res.data;
      let finalUser = user;
      if (!finalUser) {
        localStorage.setItem("token", token);
        if (refreshToken) localStorage.setItem("refreshToken", refreshToken);
        const meRes = await authService.me().catch(() => null);
        finalUser = meRes?.data?.user;
        if (!finalUser) {
          localStorage.removeItem("token");
          localStorage.removeItem("refreshToken");
          ElMessage.error("登录成功但获取用户信息失败");
          return;
        }
      }
      await userStore.login(finalUser, token, refreshToken);
      loginSucceeded = true;
      ElMessage.success("登录成功！");
      const redirect =
        typeof route.query.redirect === "string" &&
        route.query.redirect.startsWith("/")
          ? route.query.redirect
          : "/dashboard";
      try {
        await router.replace(redirect);
      } catch (navError) {
        console.warn("路由跳转失败:", navError);
      }
      if (router.currentRoute.value.path === "/login") {
        window.location.assign(redirect);
      }
      return;
    }

    ElMessage.error(res?.message || "登录失败，请重试");
  } catch (error) {
    console.error("登录错误:", error);
    if (!loginSucceeded) {
      ElMessage.error("登录失败，请重试");
    }
  } finally {
    loginLoading.value = false;
  }
};

// 处理注册
const handleRegister = async () => {
  if (!registerFormRef.value) return;

  try {
    const valid = await registerFormRef.value.validate();
    if (!valid) return;

    registerLoading.value = true;

    await authService.csrf();
    const res = await authService.register({
      username: registerForm.username,
      email: registerForm.email,
      password: registerForm.password,
      role: registerForm.role,
    });

    if (res && res.code === 0) {
      ElMessage.success("注册成功，请直接登录");
      activeTab.value = "login";
      loginForm.username = registerForm.username;
      loginForm.role = registerForm.role;
      registerForm.password = "";
      registerForm.confirmPassword = "";
      return;
    }

    ElMessage.error(res?.message || "注册失败，请重试");
  } catch (error) {
    console.error("注册错误:", error);
    ElMessage.error("注册失败，请重试");
  } finally {
    registerLoading.value = false;
  }
};

onMounted(() => {
  console.log("登录页面已加载");
});
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #2b303b 0%, #101113 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text",
    "Helvetica Neue", Helvetica, Arial, sans-serif;
  position: relative;
  overflow: hidden;
  padding: 20px;
  --el-color-primary: #1d1d1f;
  --el-color-primary-light-3: #4b4b4e;
  --el-color-primary-light-5: #7d7d80;
  --el-color-primary-light-7: #b1b1b3;
  --el-color-primary-light-8: #cbcccd;
  --el-color-primary-light-9: #e6e6e7;
  --el-color-primary-dark-2: #000000;
}

.login-container {
  width: 100%;
  max-width: 1000px;
  position: relative;
  z-index: 1;
}

.login-card {
  border: none;
  border-radius: 24px;
  background: #ffffff;
  box-shadow: 0 40px 80px rgba(0, 0, 0, 0.4), 0 16px 32px rgba(0, 0, 0, 0.2);
  overflow: hidden;
}

.login-card :deep(.el-card__body) {
  padding: 0;
}

.login-split {
  display: flex;
  min-height: 640px;
}

.login-left {
  flex: 0.45;
  background: #141416;
  padding: 50px 40px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  color: #fff;
  overflow: hidden;
  border-right: 1px solid rgba(255, 255, 255, 0.05);
}

.login-left::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: radial-gradient(
      circle at 0% 0%,
      rgba(255, 255, 255, 0.05) 0%,
      transparent 50%
    ),
    radial-gradient(
      circle at 100% 100%,
      rgba(255, 255, 255, 0.05) 0%,
      transparent 50%
    );
  z-index: 0;
}

.brand-section {
  position: relative;
  z-index: 1;
}

.logo-wrapper {
  width: 64px;
  height: 64px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 24px;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.logo-icon {
  font-size: 32px;
  color: #fff;
}

.brand-title {
  font-size: 32px;
  font-weight: 700;
  margin: 0 0 12px 0;
  letter-spacing: -0.02em;
  color: #fff;
}

.brand-subtitle {
  font-size: 16px;
  color: rgba(255, 255, 255, 0.6);
  margin: 0;
  font-weight: 400;
}

.feature-list {
  position: relative;
  z-index: 1;
  margin-top: 40px;
}

.feature-item {
  display: flex;
  align-items: center;
  margin-bottom: 20px;
  color: rgba(255, 255, 255, 0.8);
  font-size: 15px;
  transition: transform 0.3s ease;
}

.feature-item:hover {
  transform: translateX(10px);
  color: #fff;
}

.feature-item .el-icon {
  margin-right: 16px;
  font-size: 20px;
  background: rgba(255, 255, 255, 0.1);
  padding: 8px;
  border-radius: 8px;
  box-sizing: content-box;
}

.login-footer-left {
  position: relative;
  z-index: 1;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.3);
}

.login-right {
  flex: 0.55;
  padding: 40px 60px;
  background: #fff;
  display: flex;
  flex-direction: column;
  justify-content: center;
  position: relative;
}

.form-header {
  margin-bottom: 24px;
}

.form-title {
  font-size: 28px;
  font-weight: 700;
  color: #1d1d1f;
  margin: 0 0 8px 0;
}

.form-subtitle {
  font-size: 15px;
  color: #86868b;
  margin: 0;
}

.custom-tabs {
  display: flex;
  position: relative;
  background: #f5f5f7;
  border-radius: 8px;
  padding: 4px;
  margin-bottom: 24px;
  width: fit-content;
}

.tab-item {
  position: relative;
  z-index: 1;
  width: 80px;
  text-align: center;
  padding: 6px 0;
  font-size: 14px;
  font-weight: 500;
  color: #86868b;
  cursor: pointer;
  transition: color 0.3s ease;
  user-select: none;
}

.tab-item.active {
  color: #1d1d1f;
  font-weight: 600;
}

.tab-indicator {
  position: absolute;
  top: 4px;
  left: 4px;
  bottom: 4px;
  width: calc(50% - 4px);
  background: #fff;
  border-radius: 6px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.form-container {
  position: relative;
  min-height: 340px;
}

.form-wrapper {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
}

.slide-left-enter-active,
.slide-left-leave-active,
.slide-right-enter-active,
.slide-right-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.slide-left-enter-from {
  opacity: 0;
  transform: translateX(20px);
}

.slide-left-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}

.slide-right-enter-from {
  opacity: 0;
  transform: translateX(-20px);
}

.slide-right-leave-to {
  opacity: 0;
  transform: translateX(20px);
}

.el-form-item {
  margin-bottom: 18px;
}

.login-form :deep(.el-input__wrapper),
.register-form :deep(.el-input__wrapper),
.register-form :deep(.el-select .el-input__wrapper) {
  box-shadow: none;
  border: 1px solid #e5e5e5;
  border-radius: 8px;
  padding: 4px 12px;
  background-color: #fff;
  height: 40px;
  transition: all 0.2s ease;
}

.login-form :deep(.el-input__wrapper:hover),
.register-form :deep(.el-input__wrapper:hover) {
  border-color: #b1b1b3;
}

.login-form :deep(.el-input__wrapper.is-focus),
.register-form :deep(.el-input__wrapper.is-focus) {
  border-color: #1d1d1f;
  box-shadow: 0 0 0 1px #1d1d1f inset !important;
}

.login-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  margin-top: 4px;
}

.login-options :deep(.el-checkbox__label) {
  color: #666;
  font-weight: 400;
}

.login-btn,
.register-btn {
  height: 44px;
  border-radius: 8px;
  font-size: 16px;
  margin-top: 8px;
  width: 100%;
  background-color: #1d1d1f;
  border-color: #1d1d1f;
  transition: all 0.3s ease;
}

.login-btn:hover,
.register-btn:hover {
  background-color: #333;
  border-color: #333;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

@media (max-width: 900px) {
  .login-split {
    flex-direction: column;
  }

  .login-left {
    padding: 30px;
    flex: 0;
    min-height: auto;
  }

  .feature-list,
  .login-footer-left {
    display: none;
  }

  .login-right {
    padding: 30px;
    flex: 1;
    min-height: 500px;
  }

  .form-container {
    min-height: auto;
    position: static;
  }

  .form-wrapper {
    position: static;
  }
}
</style>
