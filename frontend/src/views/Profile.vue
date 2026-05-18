<template>
  <div class="profile-page">
    <div class="profile-container">
      <!-- 个人资料卡片 -->
      <el-card class="profile-card" shadow="always">
        <template #header>
          <div class="card-header">
            <span>个人资料</span>
            <el-button type="primary" @click="handleEditProfile">
              <el-icon><Edit /></el-icon>
              编辑资料
            </el-button>
          </div>
        </template>

        <div class="profile-content">
          <!-- 头像区域 -->
          <div class="avatar-section">
            <div class="avatar-container">
              <el-avatar
                :src="userStore.userInfo.avatar"
                :size="120"
                class="profile-avatar"
              >
                <el-icon><User /></el-icon>
              </el-avatar>
              <div class="avatar-overlay" @click="handleChangeAvatar">
                <el-icon><Camera /></el-icon>
                <span>更换头像</span>
              </div>
            </div>
          </div>

          <!-- 基本信息 -->
          <div class="info-section">
            <el-descriptions :column="1" border size="large">
              <el-descriptions-item label="用户名">
                <div class="info-item">
                  <span>{{ userStore.userInfo.username }}</span>
                </div>
              </el-descriptions-item>

              <el-descriptions-item label="角色">
                <div class="info-item">
                  <el-tag
                    :type="getRoleType(userStore.userInfo.role)"
                    size="large"
                  >
                    {{ getRoleName(userStore.userInfo.role) }}
                  </el-tag>
                </div>
              </el-descriptions-item>

              <el-descriptions-item label="邮箱">
                <div class="info-item">
                  <span>{{ userStore.userInfo.email }}</span>
                </div>
              </el-descriptions-item>

              <el-descriptions-item label="注册时间">
                <div class="info-item">
                  <span>{{ extendedInfo.dateJoined }}</span>
                </div>
              </el-descriptions-item>

              <el-descriptions-item label="最后登录">
                <div class="info-item">
                  <span>{{ extendedInfo.lastLogin }}</span>
                </div>
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </div>
      </el-card>

      <!-- 统计信息卡片 -->
      <el-card class="stats-card" shadow="always">
        <template #header>
          <span>个人统计</span>
        </template>

        <el-row :gutter="20">
          <el-col :span="8">
            <div class="stat-item">
              <div class="stat-icon completed">
                <el-icon><Check /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">
                  {{ personalStats.completedTasks }}
                </div>
                <div class="stat-label">已完成任务</div>
              </div>
            </div>
          </el-col>

          <el-col :span="8">
            <div class="stat-item">
              <div class="stat-icon ongoing">
                <el-icon><Loading /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">
                  {{ personalStats.ongoingTasks }}
                </div>
                <div class="stat-label">进行中任务</div>
              </div>
            </div>
          </el-col>

          <el-col :span="8">
            <div class="stat-item">
              <div class="stat-icon found">
                <el-icon><Warning /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">{{ personalStats.foundVulns }}</div>
                <div class="stat-label">发现漏洞</div>
              </div>
            </div>
          </el-col>
        </el-row>
      </el-card>

      <!-- 最近活动 -->
      <el-card class="activity-card" shadow="always">
        <template #header>
          <span>最近活动</span>
        </template>

        <el-timeline v-if="recentActivities.length > 0">
          <el-timeline-item
            v-for="activity in recentActivities"
            :key="activity.id"
            :timestamp="activity.time"
            :type="activity.type"
          >
            <div class="activity-content">
              <h4>{{ activity.title }}</h4>
              <p>{{ activity.description }}</p>
            </div>
          </el-timeline-item>
        </el-timeline>
        <el-empty v-else description="暂无活动记录" />
      </el-card>
    </div>

    <!-- 编辑资料对话框 -->
    <el-dialog v-model="editDialog.visible" title="编辑个人资料" width="500px">
      <el-form
        ref="editFormRef"
        :model="editDialog.form"
        :rules="editDialog.rules"
        label-width="80px"
      >
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="editDialog.form.username"
            placeholder="请输入用户名"
          />
        </el-form-item>

        <el-form-item label="邮箱" prop="email">
          <el-input
            v-model="editDialog.form.email"
            placeholder="请输入邮箱"
            type="email"
          />
        </el-form-item>

        <el-form-item label="新密码" prop="password">
          <el-input
            v-model="editDialog.form.password"
            placeholder="不修改请留空"
            type="password"
            show-password
          />
        </el-form-item>

        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input
            v-model="editDialog.form.confirmPassword"
            placeholder="请确认新密码"
            type="password"
            show-password
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="editDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveProfile">保存</el-button>
      </template>
    </el-dialog>

    <!-- 更换头像对话框 -->
    <el-dialog v-model="avatarDialog.visible" title="更换头像" width="400px">
      <div class="avatar-upload">
        <el-upload
          class="avatar-uploader"
          :action="uploadUrl"
          :show-file-list="false"
          :before-upload="beforeAvatarUpload"
          :on-success="handleAvatarSuccess"
        >
          <img
            v-if="avatarDialog.imageUrl"
            :src="avatarDialog.imageUrl"
            class="avatar-preview"
          />
          <div v-else class="avatar-placeholder">
            <el-icon class="avatar-uploader-icon"><Plus /></el-icon>
            <div class="upload-text">点击上传头像</div>
          </div>
        </el-upload>

        <div class="upload-tips">
          <p>支持 JPG、PNG 格式</p>
          <p>文件大小不超过 2MB</p>
          <p>建议尺寸 200x200 像素</p>
        </div>
      </div>

      <template #footer>
        <el-button @click="avatarDialog.visible = false">取消</el-button>
        <el-button
          type="primary"
          @click="handleSaveAvatar"
          :disabled="!avatarDialog.imageUrl"
        >
          保存头像
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { useUserStore } from "../stores/user";
import { me } from "../services/auth";

const userStore = useUserStore();

// 扩展信息
const extendedInfo = reactive({
  dateJoined: "--",
  lastLogin: "--",
});

// 个人统计数据
const personalStats = reactive({
  completedTasks: 0,
  ongoingTasks: 0,
  foundVulns: 0,
});

// 最近活动数据
const recentActivities = ref([]);

// 编辑资料对话框
const editDialog = reactive({
  visible: false,
  form: {
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
  },
  rules: {
    username: [
      { required: true, message: "请输入用户名", trigger: "blur" },
      {
        min: 2,
        max: 20,
        message: "用户名长度在 2 到 20 个字符",
        trigger: "blur",
      },
    ],
    email: [
      { required: true, message: "请输入邮箱地址", trigger: "blur" },
      { type: "email", message: "请输入正确的邮箱地址", trigger: "blur" },
    ],
    password: [{ min: 6, message: "密码长度不能少于6位", trigger: "blur" }],
    confirmPassword: [
      {
        validator: (rule, value, callback) => {
          if (editDialog.form.password && value !== editDialog.form.password) {
            callback(new Error("两次输入密码不一致"));
          } else {
            callback();
          }
        },
        trigger: "blur",
      },
    ],
  },
});

// 头像上传对话框
const avatarDialog = reactive({
  visible: false,
  imageUrl: "",
});

const editFormRef = ref(null);
const uploadUrl = "/api/upload/avatar"; // 上传接口地址

// 获取角色类型
const getRoleType = (role) => {
  const typeMap = {
    admin: "danger",
    collector: "warning",
    analyst: "success",
  };
  return typeMap[role] || "info";
};

// 获取角色名称
const getRoleName = (role) => {
  const nameMap = {
    admin: "管理员",
    collector: "收集员",
    analyst: "分析员",
  };
  return nameMap[role] || "未知角色";
};

// 获取当前时间
const getCurrentTime = () => {
  return new Date().toLocaleString("zh-CN");
};

// 编辑资料
const handleEditProfile = () => {
  editDialog.form = {
    username: userStore.userInfo.username,
    email: userStore.userInfo.email,
    password: "",
    confirmPassword: "",
  };
  editDialog.visible = true;
};

// 保存资料
const handleSaveProfile = async () => {
  if (!editFormRef.value) return;

  try {
    await editFormRef.value.validate();
    await new Promise((resolve) => setTimeout(resolve, 500));

    // 更新用户信息
    userStore.updateUserInfo({
      username: editDialog.form.username,
      email: editDialog.form.email,
    });

    ElMessage.success("资料更新成功");
    editDialog.visible = false;
  } catch (error) {
    console.error("保存失败:", error);
  }
};

// 更换头像
const handleChangeAvatar = () => {
  avatarDialog.imageUrl = "";
  avatarDialog.visible = true;
};

// 头像上传前检查
const beforeAvatarUpload = (file) => {
  const isJPGOrPNG = file.type === "image/jpeg" || file.type === "image/png";
  const isLt2M = file.size / 1024 / 1024 < 2;

  if (!isJPGOrPNG) {
    ElMessage.error("头像只能是 JPG 或 PNG 格式!");
    return false;
  }
  if (!isLt2M) {
    ElMessage.error("头像大小不能超过 2MB!");
    return false;
  }

  // 预览图片
  const reader = new FileReader();
  reader.onload = (e) => {
    avatarDialog.imageUrl = e.target.result;
  };
  reader.readAsDataURL(file);

  return false; // 阻止自动上传
};

// 头像上传成功
const handleAvatarSuccess = (response) => {
  avatarDialog.imageUrl = response.url;
};

// 保存头像
const handleSaveAvatar = async () => {
  try {
    // 模拟上传和保存
    await new Promise((resolve) => setTimeout(resolve, 1000));

    // 更新用户头像
    userStore.updateUserInfo({
      avatar: avatarDialog.imageUrl,
    });

    ElMessage.success("头像更新成功");
    avatarDialog.visible = false;
  } catch (error) {
    ElMessage.error("头像保存失败");
    console.error(error);
  }
};

onMounted(async () => {
  // 获取真实数据
  try {
    const res = await me();
    if (res.code === 0 && res.data) {
      const u = res.data.user;
      userStore.userInfo.email = u.email;

      // 更新扩展信息
      extendedInfo.dateJoined = u.dateJoined || "--";
      extendedInfo.lastLogin = u.lastLogin || "--";

      // 更新最近活动
      if (res.data.recentActivities) {
        recentActivities.value = res.data.recentActivities;
      }
    }
  } catch (error) {
    console.error("获取个人信息失败:", error);
  }
});
</script>

<style scoped>
.profile-page {
  padding: 0;
  margin: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.profile-container {
  flex: 1;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  /* 与其他页面保持一致：不设最大宽度，充分利用可用空间 */
}

.profile-card {
  margin-bottom: 0;
}

.profile-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.profile-card :deep(.el-card__header) {
  padding: 16px;
  border-bottom: 1px solid var(--card-border);
  background-color: var(--card-header-bg);
}

.profile-card :deep(.el-card__body) {
  padding: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header span {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
}

.card-header :deep(.el-button) {
  border-radius: 0;
  font-size: 12px;
  padding: 6px 12px;
  height: auto;
}

.profile-content {
  text-align: center;
}

.avatar-section {
  margin-bottom: 30px;
}

.avatar-container {
  position: relative;
  display: inline-block;
  cursor: pointer;
}

.profile-avatar {
  border: 4px solid var(--card-border);
  transition: all 0.3s;
}

.avatar-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.6);
  color: var(--text-primary);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  opacity: 0;
  transition: opacity 0.3s;
  border-radius: 50%;
  font-size: 14px;
}

.avatar-container:hover .avatar-overlay {
  opacity: 1;
}

.avatar-container:hover .profile-avatar {
  transform: scale(1.05);
}

.info-section {
  text-align: left;
}

.info-item {
  display: flex;
  align-items: center;
  font-size: 13px;
}

.info-section :deep(.el-descriptions) {
  border-radius: 0;
}

/* 统一描述列表（含边框模式）为暗色主题 */
.info-section :deep(.el-descriptions) {
  background-color: var(--card-bg);
}
.info-section :deep(.el-descriptions.is-bordered) {
  background-color: var(--card-bg);
}
.info-section :deep(.el-descriptions.is-bordered .el-descriptions__cell) {
  background-color: var(--card-bg);
  border-color: var(--card-border);
}
.info-section :deep(.el-descriptions.is-bordered .el-descriptions__label) {
  background-color: var(--card-header-bg);
}
.info-section :deep(.el-descriptions.is-bordered .el-descriptions__content) {
  background-color: var(--card-bg);
}

.info-section :deep(.el-descriptions__header) {
  font-size: 13px;
  font-weight: 500;
}

.info-section :deep(.el-descriptions__body) {
  font-size: 13px;
}

.info-section :deep(.el-descriptions-item__label) {
  font-weight: 600;
  color: var(--text-primary) !important;
}

.info-section :deep(.el-descriptions-item__content) {
  color: var(--text-primary) !important;
}
.info-section :deep(.el-descriptions__label) {
  color: var(--text-primary) !important;
}
.info-section :deep(.el-descriptions__content) {
  color: var(--text-primary) !important;
}

.stats-card {
  margin-bottom: 0;
}

.stats-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.stats-card :deep(.el-card__header) {
  padding: 16px;
  border-bottom: 1px solid var(--card-border);
  background-color: var(--card-header-bg);
  font-size: 14px;
  font-weight: 500;
}

.stats-card :deep(.el-card__body) {
  padding: 16px;
}

.stat-item {
  display: flex;
  align-items: center;
  text-align: left;
}

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 15px;
  font-size: 20px;
  color: white;
}

.stat-icon.completed {
  background: linear-gradient(135deg, #67c23a, #85ce61);
}

.stat-icon.ongoing {
  background: linear-gradient(135deg, #e6a23c, #f0a020);
}

.stat-icon.found {
  background: linear-gradient(135deg, #f56c6c, #f78989);
}

.stat-info {
  flex: 1;
}

.stat-number {
  font-size: 20px;
  font-weight: 500;
  color: var(--text-primary);
  line-height: 1;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.activity-card {
  margin-bottom: 0;
}

.activity-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.activity-card :deep(.el-card__header) {
  padding: 16px;
  border-bottom: 1px solid var(--card-border);
  background-color: var(--card-header-bg);
  font-size: 14px;
  font-weight: 500;
}

.activity-card :deep(.el-card__body) {
  padding: 16px;
}

.activity-content h4 {
  margin: 0 0 8px 0;
  color: var(--text-primary);
  font-size: 14px;
  font-weight: 500;
}

.activity-content p {
  margin: 0;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.5;
}

.avatar-upload {
  text-align: center;
}

.avatar-uploader {
  display: inline-block;
}

.avatar-preview {
  width: 200px;
  height: 200px;
  border-radius: 50%;
  object-fit: cover;
  border: 2px solid var(--card-border);
}

.avatar-placeholder {
  width: 200px;
  height: 200px;
  border: 2px dashed var(--card-border);
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.3s;
}

.avatar-placeholder:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.avatar-uploader-icon {
  font-size: 28px;
  margin-bottom: 8px;
}

.upload-text {
  font-size: 14px;
}

.upload-tips {
  margin-top: 20px;
  color: var(--text-secondary);
  font-size: 12px;
  line-height: 1.5;
}

.upload-tips p {
  margin: 4px 0;
}

/* 编辑资料对话框与表单在暗色模式下的可读性增强 */
[data-theme="dark"] :deep(.el-dialog__header),
[data-theme="dark"] :deep(.el-dialog__body) {
  background-color: var(--card-bg);
  color: var(--text-primary);
}
[data-theme="dark"] :deep(.el-dialog__header) {
  border-bottom: 1px solid var(--card-border);
}
[data-theme="dark"] :deep(.el-dialog__title) {
  color: var(--text-primary);
}
[data-theme="dark"] :deep(.el-form-item__label) {
  color: var(--text-primary) !important;
}
[data-theme="dark"] :deep(.el-input__wrapper),
[data-theme="dark"] :deep(.el-textarea__inner) {
  background-color: var(--card-bg);
  border-color: var(--card-border);
  color: var(--text-primary);
}
[data-theme="dark"] :deep(.el-input__inner::placeholder),
[data-theme="dark"] :deep(.el-textarea__inner::placeholder) {
  color: rgba(255, 255, 255, 0.7);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .profile-container {
    padding: 12px;
  }

  .profile-content {
    padding: 0;
  }

  .stat-item {
    flex-direction: column;
    text-align: center;
    margin-bottom: 16px;
  }

  .stat-icon {
    margin-right: 0;
    margin-bottom: 8px;
  }

  .avatar-preview,
  .avatar-placeholder {
    width: 120px;
    height: 120px;
  }

  .card-header :deep(.el-button) {
    font-size: 11px;
    padding: 4px 8px;
  }
}
</style>
