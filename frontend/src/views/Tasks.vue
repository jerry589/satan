<template>
  <div class="tasks-page">
    <el-card class="panel-card" shadow="never">
      <div class="panel-container">
        <div class="panel-header">
          <span>任务面板</span>
          <div class="panel-actions">
            <el-checkbox v-model="quickSelectAll" @change="handleSelectAll"
              >全选</el-checkbox
            >
            <el-button type="primary" @click="handleQuickStart"
              >一键开始</el-button
            >
          </div>
        </div>
        <div class="panel-body">
          <el-input
            v-model="quickTarget"
            placeholder="输入目标地址/域名/网段"
            clearable
          />
          <el-input
            v-model="quickTemplatePath"
            placeholder="模板路径(可选，仅漏洞扫描)"
            clearable
          />
          <el-checkbox-group v-model="quickSelections" class="panel-options">
            <el-checkbox
              v-for="opt in quickOptions"
              :key="opt.key"
              :label="opt.key"
              >{{ opt.label }}</el-checkbox
            >
          </el-checkbox-group>
        </div>
      </div>
    </el-card>
    <!-- 筛选和操作区域 -->
    <el-card class="filter-card" shadow="never">
      <div class="filter-container">
        <div class="filter-item">
          <el-input
            v-model="searchQuery"
            placeholder="搜索任务名称"
            clearable
            @change="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>

        <div class="filter-item">
          <el-select
            v-model="statusFilter"
            placeholder="任务状态"
            clearable
            @change="handleFilter"
          >
            <el-option label="未开始" value="未开始" />
            <el-option label="进行中" value="进行中" />
            <el-option label="已完成" value="已完成" />
            <el-option label="已暂停" value="已暂停" />
          </el-select>
        </div>

        <div class="filter-item">
          <el-select
            v-model="typeFilter"
            placeholder="任务类型"
            clearable
            @change="handleFilter"
          >
            <el-option
              v-for="opt in quickOptions"
              :key="opt.key"
              :label="opt.label"
              :value="opt.label"
            />
          </el-select>
        </div>

        <div class="filter-actions">
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button type="success" @click="handleAdd">
            <el-icon><Plus /></el-icon>
            新建任务
          </el-button>
        </div>

        <div class="view-toggle">
          <el-radio-group v-model="viewMode" size="small">
            <el-radio-button label="card">
              <el-icon><Grid /></el-icon>
            </el-radio-button>
            <el-radio-button label="list">
              <el-icon><List /></el-icon>
            </el-radio-button>
          </el-radio-group>
        </div>
      </div>
    </el-card>

    <!-- 任务卡片视图 -->
    <div v-if="viewMode === 'card'" class="cards-container">
      <div class="cards-grid">
        <div v-for="task in displayTasks" :key="task.id" class="card-item">
          <el-card
            class="task-card"
            shadow="hover"
            @click="handleViewDetail(task)"
          >
            <template #header>
              <div class="card-header">
                <span class="task-title">{{ task.name }}</span>
                <el-tag :type="getStatusType(task.status)" size="small">
                  {{ task.status }}
                </el-tag>
              </div>
            </template>

            <div class="card-content">
              <div class="task-info">
                <div class="info-item">
                  <el-icon><Flag /></el-icon>
                  <span>{{ task.type }}</span>
                </div>

                <div class="info-item">
                  <el-icon><User /></el-icon>
                  <span>{{ task.assignee }}</span>
                </div>

                <div class="info-item">
                  <el-icon><Calendar /></el-icon>
                  <span>{{ formatDate(task.startTime) }}</span>
                </div>

                <div class="info-item">
                  <el-icon><Clock /></el-icon>
                  <span>{{ formatDate(task.endTime) }}</span>
                </div>
              </div>

              <!-- 进度条 -->
              <div class="progress-section">
                <div class="progress-label">
                  <span>进度</span>
                  <span>{{ task.progress }}%</span>
                </div>
                <el-progress
                  :percentage="task.progress"
                  :color="getProgressColor(task.progress)"
                  :stroke-width="6"
                />
              </div>

              <!-- 优先级标识 -->
              <div class="priority-section">
                <el-tag
                  :type="getPriorityType(task.priority)"
                  size="small"
                  effect="plain"
                >
                  {{ task.priority }}优先级
                </el-tag>
              </div>
              <div class="tags-section" v-if="task.tags && task.tags.length">
                <el-tag
                  v-for="t in task.tags"
                  :key="t"
                  size="small"
                  style="margin-right: 6px"
                  >{{ t }}</el-tag
                >
              </div>
            </div>

            <template #footer>
              <div class="card-actions">
                <el-button
                  size="small"
                  type="primary"
                  @click.stop="handleEdit(task)"
                >
                  编辑
                </el-button>
                <el-button
                  size="small"
                  type="success"
                  @click.stop="handleStart(task)"
                  v-if="task.status === '未开始'"
                >
                  开始
                </el-button>
                <el-button
                  size="small"
                  type="warning"
                  @click.stop="handlePause(task)"
                  v-if="task.status === '进行中'"
                >
                  暂停
                </el-button>
                <el-button
                  size="small"
                  type="info"
                  @click.stop="handleResume(task)"
                  v-if="task.status === '已暂停'"
                >
                  继续
                </el-button>
                <el-button
                  size="small"
                  type="danger"
                  @click.stop="handleDelete(task)"
                >
                  删除
                </el-button>
              </div>
            </template>
          </el-card>
        </div>
      </div>
    </div>

    <!-- 任务列表视图 -->
    <el-card v-if="viewMode === 'list'" class="list-container">
      <template v-if="displayTasks.length">
        <el-table :data="displayTasks" style="width: 100%">
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="name" label="任务名称" min-width="200" />
          <el-table-column prop="type" label="类型" width="120" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="scope">
              <el-tag :type="getStatusType(scope.row.status)">
                {{ scope.row.status }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="priority" label="优先级" width="100">
            <template #default="scope">
              <el-tag :type="getPriorityType(scope.row.priority)" size="small">
                {{ scope.row.priority }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="assignee" label="负责人" width="120" />
          <el-table-column prop="progress" label="进度" width="120">
            <template #default="scope">
              <el-progress
                :percentage="scope.row.progress"
                :stroke-width="6"
                :show-text="false"
              />
              <span style="margin-left: 8px">{{ scope.row.progress }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="startTime" label="开始时间" width="180" />
          <el-table-column prop="endTime" label="截止时间" width="180" />
          <el-table-column prop="tags" label="标签" min-width="180">
            <template #default="scope">
              <el-tag
                v-for="t in scope.row.tags || []"
                :key="t"
                size="small"
                style="margin-right: 6px"
                >{{ t }}</el-tag
              >
            </template>
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="scope">
              <el-button size="small" @click="handleViewDetail(scope.row)">
                详情
              </el-button>
              <el-button
                size="small"
                type="warning"
                @click="handleEdit(scope.row)"
              >
                编辑
              </el-button>
              <el-button
                size="small"
                type="danger"
                @click="handleDelete(scope.row)"
              >
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </template>
      <template v-else>
        <el-empty description="暂无任务数据">
          <el-button type="primary" @click="loadData">刷新数据</el-button>
          <el-button type="success" @click="handleAdd" style="margin-left: 8px"
            >新建任务</el-button
          >
        </el-empty>
      </template>
    </el-card>

    <!-- 分页 -->
    <div class="pagination-wrapper">
      <el-pagination
        v-model:current-page="pagination.currentPage"
        v-model:page-size="pagination.pageSize"
        :page-sizes="[12, 24, 36, 48]"
        layout="total, sizes, prev, pager, next, jumper"
        :total="pagination.total"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>

    <!-- 新建/编辑任务对话框 -->
    <el-dialog
      v-model="taskDialog.visible"
      :title="taskDialog.isAdd ? '新建任务' : '编辑任务'"
      width="700px"
    >
      <el-form
        ref="taskFormRef"
        :model="taskDialog.form"
        :rules="taskDialog.rules"
        label-width="100px"
      >
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="任务名称" prop="name">
              <el-input
                v-model="taskDialog.form.name"
                placeholder="请输入任务名称"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="任务类型" prop="type">
              <el-select
                v-model="taskDialog.form.type"
                placeholder="请选择任务类型"
              >
                <el-option
                  v-for="opt in quickOptions"
                  :key="opt.key"
                  :label="opt.label"
                  :value="opt.label"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-select
                v-model="taskDialog.form.priority"
                placeholder="请选择优先级"
              >
                <el-option label="高" value="高" />
                <el-option label="中" value="中" />
                <el-option label="低" value="低" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="负责人" prop="assignee">
              <el-input
                v-model="taskDialog.form.assignee"
                placeholder="请输入负责人"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="开始时间" prop="startTime">
              <el-date-picker
                v-model="taskDialog.form.startTime"
                type="datetime"
                placeholder="选择开始时间"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="截止时间" prop="endTime">
              <el-date-picker
                v-model="taskDialog.form.endTime"
                type="datetime"
                placeholder="选择截止时间"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="任务描述" prop="description">
          <el-input
            v-model="taskDialog.form.description"
            type="textarea"
            :rows="4"
            placeholder="请输入任务描述"
          />
        </el-form-item>

        <el-form-item label="目标地址" prop="target">
          <el-input
            v-model="taskDialog.form.target"
            placeholder="请输入目标地址或范围"
          />
        </el-form-item>
        <el-form-item label="标签">
          <el-select
            v-model="taskDialog.form.tags"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="输入并回车添加标签"
          >
            <el-option
              v-for="t in taskDialog.form.tags"
              :key="t"
              :label="t"
              :value="t"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="附件URL">
          <el-input
            v-model="attachmentsTextAdmin"
            type="textarea"
            :rows="3"
            placeholder="以逗号分隔多个URL"
          />
        </el-form-item>
        <el-form-item v-if="!taskDialog.isAdd" label="上传附件">
          <el-upload
            :action="uploadActionUrl"
            :multiple="true"
            :limit="limitCount"
            accept=".pdf,.doc,.docx,.xls,.xlsx,.txt,.png,.jpg,.jpeg,.gif,.zip"
            v-model:file-list="uploadFileList"
            list-type="text"
            :show-file-list="true"
            :before-upload="beforeUpload"
            :on-success="onUploadSuccess"
            :on-error="onUploadError"
            :on-progress="onUploadProgress"
            :on-exceed="onUploadExceed"
          >
            <el-button type="primary">上传文件</el-button>
          </el-upload>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="taskDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveTask">保存</el-button>
      </template>
    </el-dialog>

    <!-- 任务详情对话框 -->
    <el-dialog v-model="detailDialog.visible" title="任务详情" width="800px">
      <div v-if="detailDialog.data" class="task-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="任务ID">
            {{ detailDialog.data.id }}
          </el-descriptions-item>
          <el-descriptions-item label="任务名称">
            {{ detailDialog.data.name }}
          </el-descriptions-item>
          <el-descriptions-item label="任务类型">
            {{ detailDialog.data.type }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(detailDialog.data.status)">
              {{ detailDialog.data.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="优先级">
            <el-tag :type="getPriorityType(detailDialog.data.priority)">
              {{ detailDialog.data.priority }}优先级
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="负责人">
            {{ detailDialog.data.assignee }}
          </el-descriptions-item>
          <el-descriptions-item label="开始时间">
            {{ detailDialog.data.startTime }}
          </el-descriptions-item>
          <el-descriptions-item label="截止时间">
            {{ detailDialog.data.endTime }}
          </el-descriptions-item>
          <el-descriptions-item label="标签" :span="2">
            <el-tag
              v-for="t in detailDialog.data.tags || []"
              :key="t"
              size="small"
              style="margin-right: 6px"
              >{{ t }}</el-tag
            >
          </el-descriptions-item>
          <el-descriptions-item label="附件" :span="2">
            <div>
              <div
                v-for="a in detailDialog.data.attachments || []"
                :key="a"
                style="margin-bottom: 4px"
              >
                <a :href="a" target="_blank">{{ a }}</a>
                <el-button
                  size="small"
                  type="danger"
                  plain
                  @click="removeAttachment(detailDialog.data, a)"
                  style="margin-left: 8px"
                  >移除</el-button
                >
                <div v-if="isImage(a)" style="margin-top: 4px">
                  <img
                    :src="a"
                    style="max-width: 160px; border: 1px solid #ebeef5"
                  />
                </div>
              </div>
            </div>
          </el-descriptions-item>
          <el-descriptions-item label="目标地址" :span="2">
            {{ detailDialog.data.target }}
          </el-descriptions-item>
          <el-descriptions-item label="任务描述" :span="2">
            {{ detailDialog.data.description }}
          </el-descriptions-item>
        </el-descriptions>

        <div class="progress-detail">
          <h4>执行进度</h4>
          <el-progress
            :percentage="detailDialog.data.progress"
            :color="getProgressColor(detailDialog.data.progress)"
            :stroke-width="8"
          />
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRouter } from "vue-router";
import {
  listCollectorTasks,
  createCollectorTask,
  updateCollectorTask,
  deleteCollectorTask,
  deleteTaskAttachment,
  nslookup,
  whoisQuery,
  subdomainScan,
  scanPortsAsync,
  vulnScan,
  startApiScan,
  detectWafAsync,
  detectCmsAsync,
  scanDirectoriesAsync,
  discoverHostsAsync,
} from "@/services/collector";

const router = useRouter();

// 视图模式
const viewMode = ref("card");

// 搜索和筛选
const searchQuery = ref("");
const statusFilter = ref("");
const typeFilter = ref("");

// 分页
const pagination = reactive({
  currentPage: 1,
  pageSize: 12,
  total: 0,
});

// 任务数据
const tasks = ref([]);
const loading = ref(false);

// 任务对话框
const taskDialog = reactive({
  visible: false,
  isAdd: false,
  form: {
    id: "",
    name: "",
    type: "",
    priority: "",
    assignee: "",
    startTime: "",
    endTime: "",
    description: "",
    target: "",
  },
  rules: {
    name: [{ required: true, message: "请输入任务名称", trigger: "blur" }],
    type: [{ required: true, message: "请选择任务类型", trigger: "change" }],
    priority: [{ required: true, message: "请选择优先级", trigger: "change" }],
    assignee: [{ required: true, message: "请输入负责人", trigger: "blur" }],
    startTime: [
      { required: true, message: "请选择开始时间", trigger: "change" },
    ],
    endTime: [{ required: true, message: "请选择截止时间", trigger: "change" }],
  },
});

// 详情对话框
const detailDialog = reactive({
  visible: false,
  data: null,
});

const taskFormRef = ref(null);
const attachmentsTextAdmin = ref("");
const limitCount = Number(import.meta.env?.VITE_UPLOAD_LIMIT_COUNT || 5);
const uploadFileList = ref([]);
const backendOrigin =
  typeof import.meta !== "undefined" &&
  import.meta.env &&
  import.meta.env.VITE_BACKEND
    ? import.meta.env.VITE_BACKEND
    : "";
const uploadActionUrl = computed(
  () =>
    `${backendOrigin}/api/collector/tasks/${encodeURIComponent(
      taskDialog.form.id
    )}/attachments`
);
const quickTarget = ref("");
const quickTemplatePath = ref("");
const quickSelections = ref([]);
const quickSelectAll = ref(false);
const quickOptions = [
  { key: "subdomain", label: "子域名枚举" },
  { key: "port_scan", label: "端口扫描" },
  { key: "vuln_scan", label: "漏洞扫描" },
  { key: "api_scan", label: "API安全探查" },
  { key: "waf_detect", label: "WAF识别" },
  { key: "cms_detect", label: "CMS识别" },
  { key: "dir_scan", label: "目录扫描" },
  { key: "nslookup", label: "NSLookup查询" },
  { key: "whois", label: "Whois查询" },
  { key: "host_discovery", label: "主机发现" },
];
const beforeUpload = (file) => {
  const max =
    Number(import.meta.env?.VITE_UPLOAD_MAX_SIZE_MB || 10) * 1024 * 1024;
  const okSize = file.size <= max;
  const okType =
    [
      "application/pdf",
      "application/msword",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      "application/vnd.ms-excel",
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      "text/plain",
      "image/png",
      "image/jpeg",
      "image/gif",
      "application/zip",
    ].includes(file.type) ||
    String(
      import.meta.env?.VITE_UPLOAD_ALLOWED_EXTS ||
        ".pdf,.doc,.docx,.xls,.xlsx,.txt,.png,.jpg,.jpeg,.gif,.zip"
    )
      .split(",")
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean)
      .some((ext) => (file.name || "").toLowerCase().endsWith(ext));
  if (!okSize) {
    ElMessage.error("文件超过10MB");
    return false;
  }
  if (!okType) {
    ElMessage.error("不支持的文件类型");
    return false;
  }
  return true;
};
const onUploadSuccess = (response) => {
  const ok = response && response.code === 0;
  const url = response?.data?.url || response?.url;
  if (!ok || !url) {
    ElMessage.error("上传失败");
    return;
  }
  const list = Array.isArray(taskDialog.form.attachments)
    ? [...taskDialog.form.attachments]
    : [];
  list.push(String(url));
  taskDialog.form.attachments = list;
  attachmentsTextAdmin.value = list.join(",");
  ElMessage.success("上传成功");
};
const onUploadError = () => {
  ElMessage.error("上传失败");
};
const onUploadProgress = (event, file, fileList) => {};
const onUploadExceed = () => {
  ElMessage.error(`超过最大上传数量(${limitCount})`);
};
const isImage = (u) =>
  [".png", ".jpg", ".jpeg", ".gif"].some((e) =>
    (u || "").toLowerCase().endsWith(e)
  );
const removeAttachment = async (task, url) => {
  try {
    await deleteTaskAttachment(task.id, url);
    const list = (task.attachments || []).filter((a) => a !== url);
    task.attachments = list;
    if (detailDialog.data && detailDialog.data.id === task.id)
      detailDialog.data.attachments = list;
    ElMessage.success("已移除");
  } catch (e) {
    ElMessage.error("移除失败");
  }
};

const toLocalDateTime = (d = new Date()) => {
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(
    d.getHours()
  )}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
};

const handleSelectAll = (val) => {
  quickSelections.value = val ? quickOptions.map((opt) => opt.key) : [];
};

const syncSelectAll = () => {
  quickSelectAll.value = quickSelections.value.length === quickOptions.length;
};

// 计算显示的任务
const displayTasks = computed(() => {
  let filteredTasks = [...tasks.value];

  // 搜索过滤
  if (searchQuery.value) {
    filteredTasks = filteredTasks.filter(
      (task) =>
        task.name.includes(searchQuery.value) ||
        task.description.includes(searchQuery.value)
    );
  }

  // 状态过滤
  if (statusFilter.value) {
    filteredTasks = filteredTasks.filter(
      (task) => task.status === statusFilter.value
    );
  }

  // 类型过滤
  if (typeFilter.value) {
    filteredTasks = filteredTasks.filter(
      (task) => task.type === typeFilter.value
    );
  }

  // 分页
  const start = (pagination.currentPage - 1) * pagination.pageSize;
  const end = start + pagination.pageSize;

  pagination.total = filteredTasks.length;
  return filteredTasks.slice(start, end);
});

const startQuickTask = async (key, target) => {
  if (key === "nslookup") return nslookup(target);
  if (key === "whois") return whoisQuery(target);
  if (key === "subdomain") return subdomainScan(target);
  if (key === "port_scan") return scanPortsAsync(target);
  if (key === "vuln_scan")
    return vulnScan({ target, templatePath: quickTemplatePath.value || "" });
  if (key === "api_scan") return startApiScan(target);
  if (key === "waf_detect") return detectWafAsync(target);
  if (key === "cms_detect") return detectCmsAsync(target);
  if (key === "dir_scan") return scanDirectoriesAsync(target);
  if (key === "host_discovery") return discoverHostsAsync(target);
  return null;
};

const createQuickTask = async (opt, target, extra = {}) => {
  const payload = {
    name: `${opt.label}-${target}`,
    type: opt.label,
    priority: "中",
    assignee: "系统",
    startTime: toLocalDateTime(),
    endTime: "",
    description: `自动执行${opt.label}`,
    target,
    status: "进行中",
    progress: 5,
    tags: [opt.label],
    attachments: [],
    ...extra,
  };
  return createCollectorTask(payload);
};

const handleQuickStart = async () => {
  const target = quickTarget.value.trim();
  if (!target) {
    ElMessage.error("请输入目标地址");
    return;
  }
  if (!quickSelections.value.length) {
    ElMessage.error("请选择要执行的功能");
    return;
  }
  const selected = quickOptions.filter((opt) =>
    quickSelections.value.includes(opt.key)
  );
  let successCount = 0;
  for (const opt of selected) {
    try {
      const res = await startQuickTask(opt.key, target);
      const taskId = res?.data?.taskId || res?.taskId || "";
      await createQuickTask(opt, target, { externalTaskId: taskId });
      successCount += 1;
    } catch (e) {}
  }
  if (successCount) {
    ElMessage.success(`已启动${successCount}个任务`);
    await loadData(true);
  } else {
    ElMessage.error("启动失败");
  }
};

// 获取状态标签类型
const getStatusType = (status) => {
  const typeMap = {
    未开始: "info",
    进行中: "warning",
    已完成: "success",
    已暂停: "danger",
  };
  return typeMap[status] || "info";
};

// 获取优先级标签类型
const getPriorityType = (priority) => {
  const typeMap = {
    高: "danger",
    中: "warning",
    低: "info",
  };
  return typeMap[priority] || "info";
};

// 获取进度条颜色
const getProgressColor = (progress) => {
  if (progress < 30) return "#f56c6c";
  if (progress < 70) return "#e6a23c";
  return "#67c23a";
};

// 格式化日期
const formatDate = (dateStr) => {
  return dateStr.split(" ")[0];
};

// 搜索处理
const handleSearch = () => {
  pagination.currentPage = 1;
};

// 筛选处理
const handleFilter = () => {
  pagination.currentPage = 1;
};

// 分页处理
const handleSizeChange = (val) => {
  pagination.pageSize = val;
  pagination.currentPage = 1;
};

const handleCurrentChange = (val) => {
  pagination.currentPage = val;
};

// 新建任务
const handleAdd = () => {
  taskDialog.isAdd = true;
  taskDialog.form = {
    id: "",
    name: "",
    type: "",
    priority: "",
    assignee: "",
    startTime: "",
    endTime: "",
    description: "",
    target: "",
    status: "未开始",
    progress: 0,
    tags: [],
    attachments: [],
  };
  taskDialog.visible = true;
  attachmentsTextAdmin.value = "";
};

// 编辑任务
const handleEdit = (task) => {
  taskDialog.isAdd = false;
  taskDialog.form = { ...task };
  taskDialog.visible = true;
  attachmentsTextAdmin.value = Array.isArray(task.attachments)
    ? task.attachments.join(",")
    : "";
};

// 保存任务
const handleSaveTask = async () => {
  if (!taskFormRef.value) return;

  try {
    await taskFormRef.value.validate();
    taskDialog.form.attachments = (attachmentsTextAdmin.value || "")
      .split(",")
      .map((s) => s.trim())
      .filter((s) => !!s);
    if (taskDialog.isAdd) {
      const { data } = await createCollectorTask(taskDialog.form);
      taskDialog.form.id = data?.id || taskDialog.form.id;
    } else {
      await updateCollectorTask(taskDialog.form.id, taskDialog.form);
    }
    ElMessage.success(taskDialog.isAdd ? "新建成功" : "保存成功");
    taskDialog.visible = false;
    await loadData();
  } catch (error) {
    console.error("保存失败:", error);
  }
};

// 查看详情
const handleViewDetail = (task) => {
  detailDialog.data = task;
  detailDialog.visible = true;
};

// 开始任务
const handleStart = async (task) => {
  try {
    await ElMessageBox.confirm("确定要开始这个任务吗？", "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "info",
    });

    ElMessage.success("任务已开始");
  } catch (error) {
    // 用户取消
  }
};

// 暂停任务
const handlePause = async (task) => {
  try {
    await ElMessageBox.confirm("确定要暂停这个任务吗？", "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "warning",
    });

    ElMessage.success("任务已暂停");
  } catch (error) {
    // 用户取消
  }
};

// 继续任务
const handleResume = async (task) => {
  try {
    await ElMessageBox.confirm("确定要继续这个任务吗？", "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "info",
    });

    ElMessage.success("任务已继续");
  } catch (error) {
    // 用户取消
  }
};

// 删除任务
const handleDelete = async (task) => {
  try {
    await ElMessageBox.confirm(
      "确定要删除这个任务吗？此操作不可撤销！",
      "危险操作",
      {
        confirmButtonText: "确定删除",
        cancelButtonText: "取消",
        type: "error",
      }
    );
    await deleteCollectorTask(task.id);
    ElMessage.success("删除成功");
    await loadData();
  } catch (error) {
    // 用户取消
  }
};

watch(quickSelections, () => {
  syncSelectAll();
});

const loadData = async (silent = false) => {
  try {
    const res = await listCollectorTasks();
    tasks.value = res.data?.items || [];
    return true;
  } catch (e) {
    if (!silent) {
      try {
        ElMessage.error("加载任务失败");
      } catch {}
    }
    tasks.value = [];
    return false;
  }
};

const autoRefreshEnabled = ref(true);
const failCount = ref(0);
const refreshTimer = ref(null);
const refreshBase = 10000;
const refreshMax = 60000;
const currentRefreshMs = ref(refreshBase);
const scheduleRefresh = () => {
  if (refreshTimer.value) clearTimeout(refreshTimer.value);
  refreshTimer.value = setTimeout(async () => {
    if (autoRefreshEnabled.value && !taskDialog.visible) {
      const ok = await loadData(true);
      failCount.value = ok ? 0 : Math.min(failCount.value + 1, 3);
      currentRefreshMs.value = Math.min(
        refreshBase * Math.pow(2, failCount.value),
        refreshMax
      );
    }
    scheduleRefresh();
  }, currentRefreshMs.value);
};
const onVis = () => {
  if (!document.hidden) {
    loadData(true);
  }
};
onMounted(() => {
  loadData();
  scheduleRefresh();
  document.addEventListener("visibilitychange", onVis);
});
onUnmounted(() => {
  if (refreshTimer.value) clearTimeout(refreshTimer.value);
  document.removeEventListener("visibilitychange", onVis);
});
</script>

<style scoped>
.tasks-page {
  padding: 0;
  margin: 0;
  min-height: 100%;
  display: flex;
  flex-direction: column;
  overflow: auto;
}

.panel-card {
  margin-bottom: 16px;
}

.panel-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.panel-card :deep(.el-card__body) {
  padding: 16px;
}

.panel-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
  color: var(--text-primary);
}

.panel-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.panel-body {
  display: grid;
  grid-template-columns: minmax(220px, 1.2fr) minmax(220px, 1fr);
  gap: 12px;
}

@media (max-width: 1200px) {
  .panel-body {
    grid-template-columns: 1fr;
  }
}

.panel-options {
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  gap: 12px 18px;
}

.filter-card {
  margin-bottom: 16px;
}

.filter-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.filter-card :deep(.el-card__body) {
  padding: 16px;
}

.filter-container {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.filter-item {
  flex: 1;
  min-width: 150px;
}

.filter-actions {
  display: flex;
  gap: 8px;
}

.view-toggle {
  margin-left: auto;
}

.cards-container {
  margin-bottom: 20px;
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
}

.card-item {
  height: 100%;
}

.task-card {
  height: 100%;
  cursor: pointer;
  transition: none;
}

.task-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
  height: 100%;
}

.task-card :deep(.el-card__header) {
  padding: 16px;
  border-bottom: 1px solid var(--card-border);
  background-color: var(--card-header-bg);
}

.task-card :deep(.el-card__body) {
  padding: 16px;
}

.task-card :deep(.el-card__footer) {
  padding: 16px;
  border-top: 1px solid var(--card-border);
  background-color: var(--card-header-bg);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.task-title {
  font-weight: 500;
  color: var(--text-primary);
  font-size: 14px;
}

.card-content {
  padding: 0;
}

.task-info {
  margin-bottom: 16px;
}

.info-item {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
  color: var(--text-secondary, #606266);
  font-size: 13px;
}

.info-item .el-icon {
  margin-right: 8px;
  color: var(--text-secondary, #909399);
}

.progress-section {
  margin-bottom: 16px;
}

.progress-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 13px;
  color: var(--text-secondary, #606266);
}

.priority-section {
  margin-bottom: 12px;
}

.card-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.card-actions .el-button {
  flex: 1;
  min-width: 60px;
}

.list-container {
  margin-bottom: 20px;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.task-detail {
  padding: 0;
}

.progress-detail {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.progress-detail h4 {
  margin: 0 0 16px 0;
  color: var(--text-primary);
  font-size: 16px;
  font-weight: 600;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .filter-card .el-row .el-col {
    margin-bottom: 10px;
  }

  .card-actions .el-button {
    flex: 1 1 calc(50% - 4px);
  }

  .task-card {
    margin-bottom: 16px;
  }
}

@media (max-width: 576px) {
  .card-actions .el-button {
    flex: 1 1 100%;
  }
}
</style>
