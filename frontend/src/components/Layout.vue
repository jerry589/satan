<template>
  <el-container class="layout-container">
    <!-- 顶部导航 -->
    <el-header class="layout-header">
      <div class="header-left">
        <h2 class="platform-title">SaTan-Sec渗透测试辅助平台</h2>
      </div>

      <div class="header-center">
        <div class="current-module">
          <el-tag type="primary" size="large" effect="dark">
            {{ userStore.getModuleName }}
          </el-tag>
        </div>
      </div>

      <div class="header-right">
        <div class="theme-toggle">
          <el-switch
            v-model="isDark"
            inline-prompt
            :active-icon="Sunny"
            :inactive-icon="Moon"
            size="default"
            @change="applyTheme"
          />
        </div>
        <el-dropdown @command="handleUserCommand">
          <div class="user-info">
            <el-avatar :src="userStore.userInfo.avatar" :size="32" />
            <span class="username">{{ userStore.userInfo.username }}</span>
            <el-icon class="el-icon--right"><arrow-down /></el-icon>
          </div>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile">
                <el-icon><User /></el-icon>
                个人中心
              </el-dropdown-item>
              <el-dropdown-item command="logout" divided>
                <el-icon><SwitchButton /></el-icon>
                退出登录
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <el-container class="layout-body">
      <!-- 左侧菜单 -->
      <el-aside class="layout-aside" :width="isCollapsed ? '64px' : '240px'">
        <div class="module-title">
          <div class="module-info">
            <el-icon><Grid /></el-icon>
            <span class="module-name">{{ userStore.getModuleName }}</span>
          </div>
          <el-button type="text" @click="toggleSidebar" class="sidebar-toggle">
            <el-icon size="16">
              <Expand v-if="isCollapsed" />
              <Fold v-else />
            </el-icon>
          </el-button>
        </div>

        <el-menu
          :default-active="$route.path"
          class="sidebar-menu"
          router
          :collapse="isCollapsed"
          :collapse-transition="false"
        >
          <el-tooltip
            v-for="menu in userStore.getCurrentMenu"
            :key="menu.path"
            :content="menu.name"
            placement="right"
            :disabled="!isCollapsed"
          >
            <el-menu-item :index="menu.path" class="menu-item-custom">
              <el-icon>
                <component :is="menu.icon" />
              </el-icon>
              <span class="menu-text" v-show="!isCollapsed">{{
                menu.name
              }}</span>
            </el-menu-item>
          </el-tooltip>
        </el-menu>
      </el-aside>

      <!-- 主内容区 -->
      <el-main class="layout-main">
        <div class="page-header">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item>{{
              userStore.getModuleName
            }}</el-breadcrumb-item>
            <el-breadcrumb-item>{{
              $route.meta.title || "页面"
            }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="page-content">
          <slot />
        </div>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useUserStore } from "../stores/user";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { Sunny, Moon } from "@element-plus/icons-vue";

const userStore = useUserStore();
const router = useRouter();

// 侧边栏收缩状态
const isCollapsed = ref(false);

// 切换侧边栏
const toggleSidebar = () => {
  isCollapsed.value = !isCollapsed.value;
  const aside = document.querySelector(".layout-aside");
  if (aside) {
    aside.style.width = isCollapsed.value ? "64px" : "240px";
  }
};

// 主题切换（黑夜/白天）
const isDark = ref(false);
const applyTheme = () => {
  const theme = isDark.value ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", theme);
  try {
    localStorage.setItem("theme", theme);
  } catch (_) {}
};

onMounted(() => {
  const saved = localStorage.getItem("theme");
  if (saved === "dark") {
    isDark.value = true;
  }
  applyTheme();
});

// 移除模块切换功能 - 基于用户角色固定模块，提升安全性

// 用户下拉菜单操作
const handleUserCommand = (command) => {
  switch (command) {
    case "profile":
      router.push("/profile");
      break;
    case "logout":
      ElMessageBox.confirm("确定要退出登录吗？", "提示", {
        confirmButtonText: "确定",
        cancelButtonText: "取消",
        type: "warning",
      })
        .then(() => {
          userStore.logout();
          ElMessage.success("已退出登录");
          // 跳转到登录页
          router.push("/login");
        })
        .catch(() => {
          // 用户取消
        });
      break;
  }
};
</script>

<style scoped>
.layout-container {
  height: 100vh;
  overflow: hidden;
}

.layout-header {
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-left .platform-title {
  margin: 0;
  color: var(--accent);
  font-size: 20px;
  font-weight: 600;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-center {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
}

.theme-toggle {
  display: flex;
  align-items: center;
}

.current-module {
  display: flex;
  align-items: center;
}

.current-module .el-tag {
  font-size: 14px;
  font-weight: 500;
  padding: 8px 16px;
}

.header-right .user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 6px;
  transition: background-color 0.3s;
}

.header-right .user-info:hover {
  background-color: var(--hover-bg);
}

.header-right .username {
  margin-left: 8px;
  margin-right: 4px;
  color: var(--text-primary);
  font-size: 14px;
}

.layout-aside {
  background: #001529;
  overflow: hidden;
  transition: width 0.25s ease;
  position: relative;
  display: flex;
  flex-direction: column;
}

.module-title {
  height: 64px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  background: linear-gradient(
    135deg,
    rgba(24, 144, 255, 0.15) 0%,
    rgba(24, 144, 255, 0.05) 100%
  );
  border-bottom: 1px solid rgba(24, 144, 255, 0.2);
  position: relative;
}

.module-title::before {
  content: "";
  position: absolute;
  left: 0;
  top: 0;
  width: 4px;
  height: 100%;
  background: linear-gradient(to bottom, #1890ff, #40a9ff);
}

/* 收缩状态下居中显示按钮 */
.layout-aside[style*="width: 64px"] .module-title {
  justify-content: center;
  padding: 0;
  display: flex;
  align-items: center;
  position: relative;
}

.layout-aside[style*="width: 64px"] .sidebar-toggle {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  margin: 0;
}

.module-info {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  overflow: hidden;
  transition: opacity 0.2s ease, transform 0.2s ease, width 0.2s ease;
}

.module-info .el-icon {
  font-size: 20px;
  color: var(--accent);
  filter: drop-shadow(0 0 4px rgba(24, 144, 255, 0.3));
  flex-shrink: 0;
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.module-name {
  font-weight: 600;
  letter-spacing: 0.5px;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
  white-space: nowrap;
  opacity: 1;
  transform: translateX(0);
  transition: opacity 0.2s ease, transform 0.2s ease, width 0.2s ease;
  overflow: hidden;
}

/* 收缩状态下隐藏模块信息 */
.layout-aside[style*="width: 64px"] .module-info {
  opacity: 0;
  transform: translateX(-20px);
  width: 0;
  overflow: hidden;
}

.layout-aside[style*="width: 64px"] .module-info .el-icon {
  margin: 0;
  opacity: 0;
}

.layout-aside[style*="width: 64px"] .module-name {
  opacity: 0;
  transform: translateX(-20px);
  width: 0;
}

.sidebar-toggle {
  padding: 10px;
  color: #fff;
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.1);
  cursor: pointer;
  transition: all 0.3s ease;
  border-radius: 8px;
  min-width: 36px;
  min-height: 36px;
  backdrop-filter: blur(10px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
}

.sidebar-toggle:hover {
  background: rgba(24, 144, 255, 0.3);
  border-color: rgba(24, 144, 255, 0.5);
  color: #fff;
  transform: scale(1.05);
  box-shadow: 0 4px 12px rgba(24, 144, 255, 0.2);
}

.sidebar-toggle:active {
  transform: scale(0.95);
}

.sidebar-menu {
  border: none;
  background: #001529;
  width: 100%;
  overflow-x: hidden;
  overflow-y: auto;
  flex: 1;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.sidebar-menu::-webkit-scrollbar {
  display: none;
}

.sidebar-menu .el-menu-item {
  color: rgba(255, 255, 255, 0.8);
  border-radius: 0;
  margin: 4px 12px;
  height: 48px;
  line-height: 48px;
  transition: all 0.3s ease;
  overflow: hidden;
  position: relative;
}

.sidebar-menu .el-menu-item:hover {
  background: rgba(24, 144, 255, 0.1);
  color: #fff;
}

.sidebar-menu .el-menu-item.is-active {
  background: linear-gradient(135deg, #1890ff, #40a9ff);
  color: #fff;
  border-radius: 8px;
}

/* 自定义菜单项样式 */
.menu-item-custom {
  display: flex !important;
  align-items: center;
}

.menu-item-custom .el-icon {
  min-width: 20px;
  margin-right: 12px;
  transition: all 0.3s ease;
  flex-shrink: 0;
  text-align: center;
}

.menu-text {
  opacity: 1;
  transition: all 0.3s ease;
  white-space: nowrap;
  overflow: hidden;
  flex: 1;
}

/* 收缩状态下的样式 */
.layout-aside[style*="width: 64px"] .menu-item-custom {
  justify-content: center;
  width: 100%;
  max-width: 64px;
  overflow: hidden;
}

.layout-aside[style*="width: 64px"] .menu-item-custom .el-icon {
  margin-right: 0;
  margin-left: 0;
  width: 20px;
  display: flex;
  justify-content: center;
}

.layout-aside[style*="width: 64px"] .menu-text {
  opacity: 0;
  width: 0;
  transform: translateX(-10px);
  overflow: hidden;
}

/* 收缩状态下菜单项居中 */
.layout-aside[style*="width: 64px"] .sidebar-menu .el-menu-item {
  margin: 4px 0;
  padding: 0;
  justify-content: center;
  width: 64px;
  overflow: hidden;
}

.layout-body {
  overflow: hidden;
}

.layout-main {
  background: var(--main-bg);
  padding: 0;
  height: 100%;
  overflow-y: scroll; /* 强制显示滚动区域 */
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.layout-main::-webkit-scrollbar {
  display: none;
}

.page-header {
  background: var(--header-bg);
  padding: 16px 24px;
  border-bottom: 1px solid var(--border-color);
  margin-bottom: 16px;
  position: sticky;
  top: 0;
  z-index: 10;
}

.page-content {
  padding: 0 24px 24px;
  /* 确保内容足够长时也能正常滚动 */
  min-height: calc(100% - 60px);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .layout-header {
    padding: 0 15px;
  }

  .header-center {
    display: none;
  }

  .platform-title {
    font-size: 16px !important;
  }

  .layout-main {
    padding: 15px;
  }

  .page-header {
    margin-bottom: 15px;
  }
}
</style>
