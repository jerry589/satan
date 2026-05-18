<template>
  <div class="dashboard">
    <div class="dashboard-container">
      <!-- 统计卡片 -->
      <div class="stats-grid">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon vulnerability">
              <el-icon><Warning /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-number">{{ stats.vulnerabilities }}</div>
              <div class="stat-label">漏洞总数</div>
            </div>
          </div>
        </el-card>

        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon task">
              <el-icon><List /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-number">{{ stats.tasks }}</div>
              <div class="stat-label">任务总数</div>
            </div>
          </div>
        </el-card>

        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon user">
              <el-icon><User /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-number">{{ stats.users }}</div>
              <div class="stat-label">用户总数</div>
            </div>
          </div>
        </el-card>

        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon analysis">
              <el-icon><DataAnalysis /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-number">{{ stats.analysis }}</div>
              <div class="stat-label">分析报告</div>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 内容区域 -->
      <div class="content-grid">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>最近发现的漏洞</span>
              <el-button
                type="text"
                @click="$router.push('/admin/vulnerabilities')"
              >
                查看更多
              </el-button>
            </div>
          </template>

          <el-table :data="recentVulns" style="width: 100%" max-height="300">
            <el-table-column prop="title" label="漏洞标题" width="200" />
            <el-table-column prop="level" label="风险等级" width="100">
              <template #default="scope">
                <el-tag :type="getLevelType(scope.row.level)">
                  {{ scope.row.level }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="discoveredAt" label="发现时间" />
            <template #empty>
              <el-empty description="暂无漏洞数据" />
            </template>
          </el-table>
        </el-card>
        <el-card>
          <template #header>
            <div class="card-header">
              <span>任务执行情况</span>
              <el-button type="text" @click="$router.push('/admin/tasks')">
                查看更多
              </el-button>
            </div>
          </template>

          <div class="task-progress" v-if="hasTaskData">
            <div class="progress-item">
              <div class="progress-label">
                <span>进行中</span>
                <span class="progress-value">{{ taskProgress.running }}</span>
              </div>
              <el-progress
                :percentage="taskProgress.runningPercent"
                color="#409EFF"
              />
            </div>

            <div class="progress-item">
              <div class="progress-label">
                <span>已完成</span>
                <span class="progress-value">{{ taskProgress.completed }}</span>
              </div>
              <el-progress
                :percentage="taskProgress.completedPercent"
                color="#67C23A"
              />
            </div>

            <div class="progress-item">
              <div class="progress-label">
                <span>待处理</span>
                <span class="progress-value">{{ taskProgress.pending }}</span>
              </div>
              <el-progress
                :percentage="taskProgress.pendingPercent"
                color="#E6A23C"
              />
            </div>
          </div>
          <el-empty v-else description="暂无任务数据" />
        </el-card>
      </div>

      <!-- 快捷操作 -->
      <el-card style="margin-top: 20px">
        <template #header>
          <span>快捷操作</span>
        </template>

        <div class="quick-actions">
          <el-button type="primary" @click="quickNewTask">
            <el-icon><Plus /></el-icon>
            新建任务
          </el-button>
          <el-button type="success" @click="quickUploadVuln">
            <el-icon><Upload /></el-icon>
            上传漏洞
          </el-button>
          <el-button
            type="info"
            icon="DataAnalysis"
            @click="quickGenerateReport"
          >
            生成报告
          </el-button>
          <el-button type="warning" icon="Setting" @click="quickSystemSettings">
            系统设置
          </el-button>
        </div>
      </el-card>
    </div>
    <!-- Move dialogs here, outside dashboard-container but inside dashboard -->
    <!-- 新建任务对话框 -->
    <el-dialog
      v-model="newTaskVisible"
      title="新建任务"
      width="600px"
      append-to-body
      destroy-on-close
    >
      <el-form
        ref="newTaskFormRef"
        :model="newTaskDialog.form"
        :rules="newTaskDialog.rules"
        label-width="100px"
      >
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="newTaskDialog.form.name" />
        </el-form-item>
        <el-form-item label="任务类型" prop="type">
          <el-select v-model="newTaskDialog.form.type" placeholder="请选择">
            <el-option label="漏洞扫描" value="漏洞扫描" />
            <el-option label="渗透测试" value="渗透测试" />
            <el-option label="安全审计" value="安全审计" />
            <el-option label="应急响应" value="应急响应" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级" prop="priority">
          <el-select v-model="newTaskDialog.form.priority" placeholder="请选择">
            <el-option label="高" value="高" />
            <el-option label="中" value="中" />
            <el-option label="低" value="低" />
          </el-select>
        </el-form-item>
        <el-form-item label="负责人" prop="assignee">
          <el-input v-model="newTaskDialog.form.assignee" />
        </el-form-item>
        <el-form-item label="目标">
          <el-input v-model="newTaskDialog.form.target" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input
            v-model="newTaskDialog.form.description"
            type="textarea"
            :rows="3"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="newTaskVisible = false">取消</el-button>
        <el-button type="primary" @click="saveNewTask">创建</el-button>
      </template>
    </el-dialog>

    <!-- 上传漏洞对话框 -->
    <el-dialog
      v-model="uploadVulnVisible"
      title="上传漏洞"
      width="600px"
      append-to-body
      destroy-on-close
    >
      <el-form
        ref="uploadFormRef"
        :model="uploadVulnDialog.form"
        :rules="uploadVulnDialog.rules"
        label-width="100px"
      >
        <el-form-item label="漏洞标题" prop="title">
          <el-input v-model="uploadVulnDialog.form.title" />
        </el-form-item>
        <el-form-item label="目标地址" prop="target">
          <el-input v-model="uploadVulnDialog.form.target" />
        </el-form-item>
        <el-form-item label="风险等级" prop="level">
          <el-select v-model="uploadVulnDialog.form.level" placeholder="请选择">
            <el-option label="高危" value="高危" />
            <el-option label="中危" value="中危" />
            <el-option label="低危" value="低危" />
          </el-select>
        </el-form-item>
        <el-form-item label="漏洞描述">
          <el-input
            v-model="uploadVulnDialog.form.description"
            type="textarea"
            :rows="3"
          />
        </el-form-item>
        <el-form-item label="影响范围">
          <el-input
            v-model="uploadVulnDialog.form.impact"
            type="textarea"
            :rows="3"
          />
        </el-form-item>
        <el-form-item label="修复建议">
          <el-input
            v-model="uploadVulnDialog.form.solution"
            type="textarea"
            :rows="3"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadVulnVisible = false">取消</el-button>
        <el-button type="primary" @click="saveUploadVuln">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useUserStore } from "@/stores/user";
import { ElMessage } from "element-plus";
import { createCollectorTask } from "@/services/collector";
import { getDashboardStats } from "@/services/dashboard";

// 统计数据
const stats = ref({
  vulnerabilities: 0,
  tasks: 0,
  users: 0,
  analysis: 0,
});

// 最近漏洞数据
const recentVulns = ref([]);

// 任务进度数据
const taskProgress = ref({
  running: 0,
  completed: 0,
  pending: 0,
  runningPercent: 0,
  completedPercent: 0,
  pendingPercent: 0,
});

// 计算属性：判断是否有任务数据
const hasTaskData = computed(() => {
  return (
    taskProgress.value.running > 0 ||
    taskProgress.value.completed > 0 ||
    taskProgress.value.pending > 0
  );
});

// 获取风险等级标签类型
const getLevelType = (level) => {
  const typeMap = {
    高危: "danger",
    中危: "warning",
    低危: "info",
  };
  return typeMap[level] || "info";
};

const router = useRouter();
const userStore = useUserStore();

const newTaskDialog = reactive({
  form: {
    id: "",
    name: "",
    type: "",
    priority: "中",
    assignee: "",
    startTime: "",
    endTime: "",
    description: "",
    target: "",
    status: "未开始",
    progress: 0,
    tags: [],
    attachments: [],
  },
  rules: {
    name: [{ required: true, message: "请输入任务名称", trigger: "blur" }],
    type: [{ required: true, message: "请选择任务类型", trigger: "change" }],
    priority: [{ required: true, message: "请选择优先级", trigger: "change" }],
    assignee: [{ required: true, message: "请输入负责人", trigger: "blur" }],
  },
});
const newTaskVisible = ref(false);
const newTaskFormRef = ref(null);
const quickNewTask = () => {
  alert("正在打开新建任务弹窗...");
  console.log("点击新建任务按钮");
  newTaskVisible.value = true;
  newTaskDialog.form = {
    id: Date.now(),
    name: "",
    type: "",
    priority: "中",
    assignee: userStore.userInfo.username || "",
    startTime: "",
    endTime: "",
    description: "",
    target: "",
    status: "未开始",
    progress: 0,
    tags: [],
    attachments: [],
  };
  ElMessage.info("打开新建任务弹窗");
};
const saveNewTask = async () => {
  if (!newTaskFormRef.value) return;
  await newTaskFormRef.value.validate();
  try {
    const { data } = await createCollectorTask(newTaskDialog.form);
    newTaskDialog.form.id = data?.id || newTaskDialog.form.id;
    newTaskVisible.value = false;
    ElMessage.success("任务已创建");
  } catch (e) {
    ElMessage.error("创建失败");
  }
};

const uploadVulnDialog = reactive({
  form: {
    title: "",
    target: "",
    level: "",
    description: "",
    impact: "",
    solution: "",
  },
  rules: {
    title: [{ required: true, message: "请输入漏洞标题", trigger: "blur" }],
    target: [{ required: true, message: "请输入目标地址", trigger: "blur" }],
    level: [{ required: true, message: "请选择风险等级", trigger: "change" }],
  },
});
const uploadVulnVisible = ref(false);
const uploadFormRef = ref(null);
const quickUploadVuln = () => {
  alert("正在打开上传漏洞弹窗...");
  console.log("点击上传漏洞按钮");
  uploadVulnVisible.value = true;
  uploadVulnDialog.form = {
    title: "",
    target: "",
    level: "",
    description: "",
    impact: "",
    solution: "",
  };
  ElMessage.info("打开上传漏洞弹窗");
};
const saveUploadVuln = async () => {
  if (!uploadFormRef.value) return;
  await uploadFormRef.value.validate();
  try {
    const key = "quick_vulns";
    const list = JSON.parse(localStorage.getItem(key) || "[]");
    const item = {
      id: Date.now(),
      status: "待修复",
      discoveredAt: new Date().toLocaleString().replace(/\//g, "-"),
      ...uploadVulnDialog.form,
    };
    list.unshift(item);
    localStorage.setItem(key, JSON.stringify(list));
    uploadVulnVisible.value = false;
    ElMessage.success("漏洞已记录");
    const role = userStore.userInfo.role || "collector";
    if (role === "collector") router.push("/collector/vuln-storage");
    else if (role === "analyst") router.push("/analyst/vuln-storage");
    else router.push("/admin/vulnerabilities");
  } catch {
    ElMessage.error("保存失败");
  }
};
const quickGenerateReport = () => {
  const role = userStore.userInfo.role || "admin";
  const map = {
    admin: "/admin/tasks",
    collector: "/collector/vuln-analysis",
    analyst: "/analyst/tasks",
  };
  router.push(map[role] || "/admin/tasks");
};
const quickSystemSettings = () => {
  const role = userStore.userInfo.role || "admin";
  const map = {
    admin: "/profile",
    collector: "/collector/target-info",
    analyst: "/analyst/tasks",
  };
  router.push(map[role] || "/profile");
};

onMounted(async () => {
  try {
    const { data } = await getDashboardStats();
    if (data) {
      if (data.stats) stats.value = data.stats;
      if (data.recentVulns) recentVulns.value = data.recentVulns;
      if (data.taskProgress) taskProgress.value = data.taskProgress;
    }
  } catch (error) {
    console.error("Failed to fetch dashboard stats:", error);
  }
});
</script>

<style scoped>
.dashboard {
  padding: 0;
  margin: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.dashboard-container {
  flex: 1;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

.content-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.stat-card {
  border-radius: 0;
  transition: none;
  cursor: default;
}

.stat-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.stat-card :deep(.el-card__body) {
  padding: 16px;
}

.content-grid :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.content-grid :deep(.el-card__header) {
  padding: 16px;
  border-bottom: 1px solid var(--card-border);
  background-color: var(--card-header-bg);
}

.content-grid :deep(.el-card__body) {
  padding: 16px;
}

.stat-content {
  display: flex;
  align-items: center;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 16px;
  font-size: 24px;
  color: #fff;
}

.stat-icon.vulnerability {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.stat-icon.task {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.stat-icon.user {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.stat-icon.analysis {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
}

.stat-info {
  flex: 1;
}

.stat-number {
  font-size: 24px;
  font-weight: 500;
  color: var(--text-primary);
  line-height: 1;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 8px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.task-progress {
  padding: 10px 0;
}

.progress-item {
  margin-bottom: 20px;
}

.progress-item:last-child {
  margin-bottom: 0;
}

.progress-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 14px;
  color: var(--text-secondary);
}

.progress-value {
  font-weight: 600;
  color: var(--text-primary);
}

/* 表格与空状态背景与卡片保持一致（暗色） */
.content-grid :deep(.el-table),
.content-grid :deep(.el-table__header-wrapper),
.content-grid :deep(.el-table__body-wrapper),
.content-grid :deep(.el-table__empty-block),
.content-grid :deep(.el-table__inner-wrapper) {
  background-color: var(--card-bg);
}

.content-grid :deep(.el-empty) {
  background-color: var(--card-bg);
}

.quick-actions {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.quick-actions .el-button {
  flex: 1;
  min-width: 120px;
}

@media (max-width: 768px) {
  .quick-actions .el-button {
    flex: 1 1 calc(50% - 8px);
  }
}
</style>
