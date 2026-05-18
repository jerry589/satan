<template>
  <div class="collector-tasks-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>任务信息管理 - 收集员</span>
          <el-button type="success" @click="toggleMyTasks">
            <el-icon><List /></el-icon>
            {{ myOnly ? "全部任务" : "我的任务" }}
          </el-button>
        </div>
      </template>

      <div class="filter-bar">
        <el-input
          v-model="searchQuery"
          placeholder="搜索任务名称"
          clearable
          @change="applyFilters"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

        <el-select
          v-model="statusFilter"
          placeholder="任务状态"
          clearable
          @change="applyFilters"
        >
          <el-option label="未开始" value="未开始" />
          <el-option label="进行中" value="进行中" />
          <el-option label="已完成" value="已完成" />
          <el-option label="已暂停" value="已暂停" />
          <el-option label="失败" value="失败" />
        </el-select>

        <el-select
          v-model="typeFilter"
          placeholder="任务类型"
          clearable
          @change="applyFilters"
        >
          <el-option label="漏洞扫描" value="漏洞扫描" />
          <el-option label="渗透测试" value="渗透测试" />
          <el-option label="安全审计" value="安全审计" />
          <el-option label="应急响应" value="应急响应" />
        </el-select>

        <div class="filter-actions">
          <el-button type="primary" @click="applyFilters">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button type="success" @click="handleAdd">
            <el-icon><Plus /></el-icon>
            新建任务
          </el-button>
        </div>
      </div>

      <template v-if="tableData.length">
        <el-table :data="tableData" style="width: 100%">
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="name" label="任务名称" min-width="200" />
          <el-table-column prop="type" label="类型" width="120" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="scope">
              <el-tag :type="getStatusType(scope.row.status)">{{
                scope.row.status
              }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="priority" label="优先级" width="100">
            <template #default="scope">
              <el-tag
                :type="getPriorityType(scope.row.priority)"
                size="small"
                >{{ scope.row.priority }}</el-tag
              >
            </template>
          </el-table-column>
          <el-table-column prop="assignee" label="负责人" width="120" />
          <el-table-column prop="progress" label="进度" width="160">
            <template #default="scope">
              <el-progress
                :percentage="scope.row.progress"
                :color="getProgressColor(scope.row.progress)"
                :stroke-width="6"
              />
            </template>
          </el-table-column>
          <el-table-column prop="startTime" label="开始时间" width="160" />
          <el-table-column prop="endTime" label="截止时间" width="160" />
          <el-table-column label="操作" width="260" fixed="right">
            <template #default="scope">
              <el-button
                size="small"
                type="primary"
                @click="handleView(scope.row)"
                >详情</el-button
              >
              <el-button
                size="small"
                type="warning"
                @click="handleEdit(scope.row)"
                >编辑</el-button
              >
              <el-button
                v-if="
                  scope.row.source !== 'ops' && scope.row.status !== '已完成'
                "
                size="small"
                type="success"
                @click="markComplete(scope.row)"
                >完成</el-button
              >
              <el-button
                v-if="
                  scope.row.source === 'ops' && scope.row.status === '进行中'
                "
                size="small"
                type="danger"
                @click="opsStore.cancelOp(scope.row._raw.id)"
                >取消</el-button
              >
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

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.currentPage"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="pagination.total"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>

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
                  <el-option label="漏洞扫描" value="漏洞扫描" />
                  <el-option label="渗透测试" value="渗透测试" />
                  <el-option label="安全审计" value="安全审计" />
                  <el-option label="应急响应" value="应急响应" />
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

          <el-form-item label="目标">
            <el-input
              v-model="taskDialog.form.target"
              placeholder="目标域名或IP"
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
          <el-form-item label="任务描述">
            <el-input
              v-model="taskDialog.form.description"
              type="textarea"
              :rows="3"
              placeholder="请输入任务描述"
            />
          </el-form-item>
          <el-form-item label="附件URL">
            <el-input
              v-model="attachmentsText"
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

      <el-dialog v-model="detailDialog.visible" title="任务详情" width="600px">
        <div v-if="detailDialog.data" class="detail-content">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="ID">{{
              detailDialog.data.id
            }}</el-descriptions-item>
            <el-descriptions-item label="类型">{{
              detailDialog.data.type
            }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="getStatusType(detailDialog.data.status)">{{
                detailDialog.data.status
              }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="优先级">
              <el-tag
                :type="getPriorityType(detailDialog.data.priority)"
                size="small"
                >{{ detailDialog.data.priority }}</el-tag
              >
            </el-descriptions-item>
            <el-descriptions-item label="负责人">{{
              detailDialog.data.assignee
            }}</el-descriptions-item>
            <el-descriptions-item label="目标">{{
              detailDialog.data.target
            }}</el-descriptions-item>
            <el-descriptions-item label="开始时间">{{
              detailDialog.data.startTime
            }}</el-descriptions-item>
            <el-descriptions-item label="截止时间">{{
              detailDialog.data.endTime
            }}</el-descriptions-item>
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
          </el-descriptions>
          <div class="detail-section">
            <h4>任务描述</h4>
            <p>{{ detailDialog.data.description }}</p>
          </div>
        </div>
        <template #footer>
          <el-button @click="detailDialog.visible = false">关闭</el-button>
        </template>
      </el-dialog>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch, onUnmounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Search, Plus, List } from "@element-plus/icons-vue";
import { useUserStore } from "@/stores/user";
import { useOpsStore } from "@/stores/ops";
import {
  listCollectorTasks,
  createCollectorTask,
  updateCollectorTask,
  deleteCollectorTask,
} from "@/services/collector";

const userStore = useUserStore();
const opsStore = useOpsStore();
const searchQuery = ref("");
const statusFilter = ref("");
const typeFilter = ref("");
const myOnly = ref(false);

const pagination = reactive({ currentPage: 1, pageSize: 12, total: 0 });
const tasks = ref([]);
const tableData = ref([]);
const loadingRemote = ref(false);

const taskDialog = reactive({
  visible: false,
  isAdd: false,
  form: {
    id: "",
    name: "",
    type: "",
    status: "未开始",
    priority: "中",
    assignee: "",
    startTime: "",
    endTime: "",
    description: "",
    target: "",
    progress: 0,
    tags: [],
    attachments: [],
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

const detailDialog = reactive({ visible: false, data: null });
const taskFormRef = ref(null);
const attachmentsText = ref("");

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
const limitCount = Number(import.meta.env?.VITE_UPLOAD_LIMIT_COUNT || 5);
const uploadFileList = ref([]);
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
  attachmentsText.value = list.join(",");
  ElMessage.success("上传成功");
};
const onUploadError = () => {
  ElMessage.error("上传失败");
};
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
const onUploadProgress = (event, file, fileList) => {};
const onUploadExceed = () => {
  ElMessage.error(`超过最大上传数量(${limitCount})`);
};

const liveRows = computed(() => {
  const typeMap = {
    wafDetection: "漏洞扫描",
    directoryScan: "漏洞扫描",
    cmsDetection: "安全审计",
    portScan: "漏洞扫描",
    hostDiscovery: "应急响应",
  };
  const statusMap = {
    running: "进行中",
    completed: "已完成",
    canceled: "已暂停",
    failed: "失败",
    queued: "未开始",
  };
  const nameMap = {
    wafDetection: "WAF检测",
    directoryScan: "目录扫描",
    cmsDetection: "CMS识别",
    portScan: "端口扫描",
    hostDiscovery: "主机发现",
  };
  const username = userStore.userInfo.username || "";
  return (opsStore.ops || []).map((op) => {
    const target = op?.params?.target || op?.params?.network || "";
    return {
      id: op.id,
      name: `${nameMap[op.type] || op.type} - ${target}`,
      type: typeMap[op.type] || "漏洞扫描",
      status: statusMap[op.status] || "未开始",
      priority: "中",
      assignee: username,
      startTime: op.startedAt ? new Date(op.startedAt).toLocaleString() : "",
      endTime: op.finishedAt ? new Date(op.finishedAt).toLocaleString() : "",
      progress: Number(op.progress) || 0,
      target,
      description: "",
      source: "ops",
      _raw: op,
    };
  });
});

const getStatusType = (status) => {
  const t = {
    未开始: "info",
    进行中: "warning",
    已完成: "success",
    已暂停: "danger",
    失败: "danger",
  };
  return t[status] || "info";
};
const getPriorityType = (p) => {
  const t = { 高: "danger", 中: "warning", 低: "info" };
  return t[p] || "info";
};
const getProgressColor = (v) => {
  if (v < 30) return "#f56c6c";
  if (v < 70) return "#e6a23c";
  return "#67c23a";
};

const loadData = async (silent = false) => {
  loadingRemote.value = true;
  try {
    const res = await listCollectorTasks();
    const remote = (res.data?.items || []).map((t) => ({
      ...t,
      source: "manual",
    }));
    tasks.value = [...remote, ...liveRows.value];
    return true;
  } catch (e) {
    if (!silent) ElMessage.error("加载任务失败，已展示实时任务");
    tasks.value = [...liveRows.value];
    return false;
  } finally {
    loadingRemote.value = false;
    applyFilters();
  }
};

const applyFilters = () => {
  let data = [...tasks.value];
  if (searchQuery.value)
    data = data.filter((x) => x.name.includes(searchQuery.value));
  if (statusFilter.value)
    data = data.filter((x) => x.status === statusFilter.value);
  if (typeFilter.value) data = data.filter((x) => x.type === typeFilter.value);
  if (myOnly.value)
    data = data.filter((x) => x.assignee === userStore.userInfo.username);
  pagination.total = data.length;
  const start = (pagination.currentPage - 1) * pagination.pageSize;
  const end = start + pagination.pageSize;
  tableData.value = data.slice(start, end);
};

const handleSizeChange = (v) => {
  pagination.pageSize = v;
  pagination.currentPage = 1;
  applyFilters();
};
const handleCurrentChange = (v) => {
  pagination.currentPage = v;
  applyFilters();
};

const handleAdd = () => {
  taskDialog.isAdd = true;
  taskDialog.form = {
    id: Date.now(),
    name: "",
    type: "",
    status: "未开始",
    priority: "中",
    assignee: userStore.userInfo.username || "",
    startTime: "",
    endTime: "",
    description: "",
    target: "",
    progress: 0,
    tags: [],
    attachments: [],
  };
  taskDialog.visible = true;
  attachmentsText.value = "";
};
const handleEdit = (task) => {
  taskDialog.isAdd = false;
  taskDialog.form = { ...task };
  taskDialog.visible = true;
  attachmentsText.value = Array.isArray(task.attachments)
    ? task.attachments.join(",")
    : "";
};
const handleSaveTask = async () => {
  if (!taskFormRef.value) return;
  await taskFormRef.value.validate();
  try {
    taskDialog.form.attachments = (attachmentsText.value || "")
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
  } catch (e) {
    ElMessage.error("保存失败");
  }
};
const handleView = (row) => {
  detailDialog.data = row;
  detailDialog.visible = true;
};
const markComplete = async (row) => {
  try {
    await ElMessageBox.confirm("确认标记为已完成？", "提示", {
      type: "success",
    });
    row.status = "已完成";
    row.progress = 100;
    try {
      if (row.source === "manual") {
        await updateCollectorTask(row.id, row);
      }
    } catch {}
    ElMessage.success("已完成");
    await loadData();
  } catch (e) {}
};
const toggleMyTasks = () => {
  myOnly.value = !myOnly.value;
  pagination.currentPage = 1;
  applyFilters();
};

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
    if (task.source === "manual") {
      await deleteCollectorTask(task.id);
    }
    ElMessage.success("删除成功");
    await loadData();
  } catch (error) {}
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
    if (
      autoRefreshEnabled.value &&
      !taskDialog.visible &&
      !loadingRemote.value
    ) {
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

watch(
  liveRows,
  () => {
    loadData();
  },
  { deep: true }
);
</script>

<style scoped>
.collector-tasks-page {
  padding: 0;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.filter-bar {
  display: flex;
  gap: 12px;
  padding: 16px;
  align-items: center;
}
.filter-actions {
  display: flex;
  gap: 10px;
  margin-left: auto;
}
.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}
.detail-content {
  padding: 0;
}
.detail-section {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}
.detail-section h4 {
  margin: 0 0 8px 0;
}
</style>
