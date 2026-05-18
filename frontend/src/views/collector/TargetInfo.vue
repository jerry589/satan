<template>
  <div class="target-info-page">
    <el-card class="search-card" shadow="never">
      <div class="search-bar">
        <el-input
          v-model="targetInput"
          placeholder="请输入目标域名或IP，如 example.com 或 1.2.3.4"
          clearable
          @keyup.enter="handleQuery"
        />
        <el-button type="primary" :loading="loading" @click="handleQuery"
          >查询</el-button
        >
      </div>
      <div class="tips">
        支持从后端（Django）获取端口信息与技术栈，分板块展示。
      </div>
    </el-card>

    <div v-if="lastError" class="error-box">
      <el-alert :title="`请求失败：${lastError}`" type="error" show-icon />
    </div>

    <div class="grid">
      <el-card class="grid-item" shadow="always">
        <template #header>
          <div class="card-header">
            <span>端口信息</span>
            <el-tag size="small" type="info">Ports</el-tag>
          </div>
        </template>
        <PortsTable :ports="ports" :loading="loadingPorts" />
      </el-card>

      <el-card class="grid-item" shadow="always">
        <template #header>
          <div class="card-header">
            <span>技术栈识别</span>
            <el-tag size="small" type="info">Tech Stack</el-tag>
          </div>
        </template>
        <TechStackCards :groups="techGroups" :loading="loadingStack" />
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import PortsTable from "@/components/collector/PortsTable.vue";
import TechStackCards from "@/components/collector/TechStackCards.vue";
import { getTargetPorts, getTargetTechStack } from "@/services/collector";
import { ElMessage } from "element-plus";

const targetInput = ref("");
const loading = ref(false);
const loadingPorts = ref(false);
const loadingStack = ref(false);
const ports = ref([]);
const techStack = ref({ frontend: [], backend: [], middleware: [] });
const techGroups = ref([]);
const lastError = ref("");

const handleQuery = async () => {
  if (!targetInput.value) {
    ElMessage.warning("请输入目标域名或IP");
    return;
  }
  lastError.value = "";
  loading.value = true;
  loadingPorts.value = true;
  loadingStack.value = true;
  try {
    const [portsRes, stackRes] = await Promise.all([
      getTargetPorts(targetInput.value).finally(
        () => (loadingPorts.value = false)
      ),
      getTargetTechStack(targetInput.value).finally(
        () => (loadingStack.value = false)
      ),
    ]);

    const portsData = portsRes?.data;
    if (Array.isArray(portsData)) {
      ports.value = portsData;
    } else if (portsData && typeof portsData === "object") {
      const open = Array.isArray(portsData.open) ? portsData.open : [];
      const closed = Array.isArray(portsData.closed) ? portsData.closed : [];
      ports.value = [...open, ...closed].map((p) => ({
        port: p.port,
        protocol: "tcp",
        service: p.service || "",
        product: p.product || "",
        version: p.version || "",
        status: p.status,
      }));
    } else {
      ports.value = [];
    }

    const stackData = stackRes?.data;
    techStack.value = {
      frontend: stackData?.frontend || [],
      backend: stackData?.backend || [],
      middleware: stackData?.middleware || [],
    };
    techGroups.value = normalizeToGroups(stackData);
  } catch (e) {
    lastError.value = e?.message || "查询失败";
    ElMessage.error(`查询失败：${lastError.value}`);
  } finally {
    loading.value = false;
  }
};

// 将多来源结构归一化为可分组展示
function normalizeToGroups(raw) {
  // 1. 定义分类映射表
  const categoryGroups = {
    Frontend: [
      "JavaScript frameworks",
      "UI frameworks",
      "JavaScript libraries",
      "Font scripts",
      "Mobile frameworks",
      "Editors",
      "Rich text editors",
      "JavaScript graphics",
    ],
    Backend: [
      "Web servers",
      "Programming languages",
      "Operating systems",
      "CMS",
      "Database managers",
      "Web frameworks",
      "E-commerce",
      "Blogs",
      "Wikis",
      "Issue trackers",
      "LMS",
      "Forum software",
      "PaaS",
      "Containers",
      "Search engines",
      "Web server extensions",
      "Databases",
    ],
    Middleware: [
      "Reverse proxies",
      "Caching",
      "Load balancers",
      "CDN",
      "WAF",
      "Security",
    ],
    Tools: [
      "Analytics",
      "Widgets",
      "Tag managers",
      "SEO",
      "Marketing",
      "Build CI systems",
      "Maps",
      "Video players",
      "Comment systems",
      "Captchas",
      "Advertising networks",
      "Cookie compliance",
      "A/B Testing",
    ],
  };

  // 反向映射：子类 -> 大类
  const subToMain = new Map();
  for (const [main, subs] of Object.entries(categoryGroups)) {
    for (const sub of subs) {
      subToMain.set(sub, main);
    }
  }
  if (raw && raw.technologies && raw.categories) {
    const idToCategory = new Map(
      raw.categories.map((c) => [
        c.id ?? c.slug ?? c.name,
        c.name ?? c.slug ?? c.id,
      ])
    );

    // 初始化大类结果
    const mainGroups = {
      Frontend: [],
      Backend: [],
      Middleware: [],
      Tools: [],
      Miscellaneous: [],
    };

    const addedItems = new Set(); // 防止同一技术因多个分类重复出现

    for (const tech of raw.technologies) {
      const techName = tech.name || tech.slug || "Unknown";
      if (addedItems.has(techName)) continue;

      const version = tech.version || "";
      const cats = tech.categories || tech.categoryIds || [];
      const item = { name: techName, version };

      let assignedMain = "Miscellaneous";

      // 尝试根据子分类找到对应的大类
      if (cats.length > 0) {
        for (const cid of cats) {
          const catName = idToCategory.get(cid) || cid;
          if (subToMain.has(catName)) {
            assignedMain = subToMain.get(catName);
            break; // 找到一个匹配的大类即可
          }
        }
      }

      // 如果没有匹配到预定义的，尝试根据名称启发式归类（可选）
      if (assignedMain === "Miscellaneous") {
      }

      if (mainGroups[assignedMain]) {
        mainGroups[assignedMain].push(item);
        addedItems.add(techName);
      } else {
        mainGroups.Miscellaneous.push(item);
        addedItems.add(techName);
      }
    }

    // 转换为最终数组格式，并过滤掉空的组
    const result = [];
    const order = [
      "Frontend",
      "Backend",
      "Middleware",
      "Tools",
      "Miscellaneous",
    ];

    for (const key of order) {
      if (mainGroups[key] && mainGroups[key].length > 0) {
        result.push({
          title:
            key === "Miscellaneous"
              ? "其他 (Miscellaneous)"
              : key === "Frontend"
              ? "前端 (Frontend)"
              : key === "Backend"
              ? "后端 (Backend)"
              : key === "Middleware"
              ? "中间件/设施 (Infrastructure)"
              : key === "Tools"
              ? "工具/服务 (Tools)"
              : key,
          items: mainGroups[key],
        });
      }
    }
    return result;
  }
  if (raw && (raw.frontend || raw.backend || raw.middleware)) {
  }

  // 兜底
  return [];
}

function toNameVersion(arr, type) {
  return (arr || []).map((i) => ({
    name: i.name || i,
    version: i.version,
    type,
  }));
}
</script>

<style scoped>
/* 简约大气的整体布局 */
.target-info-page {
  padding: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

/* 搜索卡片样式 - 去除多余装饰 */
.search-card {
  margin-bottom: 0;
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-bottom: 1px solid var(--card-border);
  overflow: hidden;
  flex-shrink: 0;
}

.search-card :deep(.el-card__body) {
  padding: 16px 24px;
}

/* 搜索栏样式 - 简化设计 */
.search-bar {
  display: flex;
  gap: 12px;
  align-items: center;
}

.search-bar :deep(.el-input) {
  flex: 1;
  border-radius: 3px;
}

.search-bar :deep(.el-input__wrapper) {
  border-radius: 3px;
  transition: all 0.2s ease;
  padding: 8px 12px;
}

.search-bar :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--card-border);
}

.search-bar :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px var(--accent);
}

.search-bar :deep(.el-input__inner) {
  font-size: 13px;
  color: var(--text-primary);
}

.search-bar :deep(.el-input__inner::placeholder) {
  color: #a8abb2;
}

/* 按钮样式 - 简化 */
.search-bar :deep(.el-button) {
  border-radius: 3px;
  font-weight: normal;
  padding: 8px 16px;
  font-size: 13px;
}

/* 提示文字样式 - 简化 */
.tips {
  color: var(--text-secondary, #909399);
  margin-top: 8px;
  font-size: 12px;
  line-height: 1.4;
  padding: 6px 8px;
  background-color: var(--hover-bg);
  border-radius: 3px;
  border-left: 2px solid var(--accent);
}

/* 错误提示样式 */
.error-box {
  margin-bottom: 0;
  padding: 12px 24px;
  border-bottom: 1px solid var(--card-border);
}

.error-box :deep(.el-alert) {
  border-radius: 3px;
  border: 1px solid var(--card-border);
  background-color: var(--hover-bg);
}

/* 网格布局 - 充分利用空间 */
.grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 0;
  flex: 1;
  min-height: 0;
}

@media (min-width: 992px) {
  .grid {
    grid-template-columns: 1fr 1fr;
  }
}

/* 网格项样式 - 简化设计 */
.grid-item {
  min-height: 0;
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-right: 1px solid var(--card-border);
  border-bottom: 1px solid var(--card-border);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.grid-item:last-child {
  border-right: none;
}

/* 卡片头部样式 - 简化 */
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 500;
  color: var(--text-primary);
  font-size: 14px;
}

.card-header span {
  display: flex;
  align-items: center;
  gap: 6px;
}

/* 标签样式 - 简化 */
.card-header :deep(.el-tag) {
  font-weight: normal;
  padding: 2px 6px;
  border-radius: 2px;
  font-size: 11px;
  border: none;
}

.card-header :deep(.el-tag.el-tag--info) {
  background: var(--hover-bg);
  color: var(--text-primary);
}

/* 卡片内容区域 - 充分利用空间 */
.grid-item :deep(.el-card__header) {
  padding: 12px 16px;
  border-bottom: 1px solid var(--card-border);
  background: var(--card-header-bg);
}

.grid-item :deep(.el-card__body) {
  padding: 16px;
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .search-card :deep(.el-card__body) {
    padding: 12px 16px;
  }

  .search-bar {
    flex-direction: column;
    gap: 8px;
  }

  .search-bar :deep(.el-button) {
    width: 100%;
    padding: 8px;
  }

  .grid {
    grid-template-columns: 1fr;
  }

  .grid-item {
    border-right: none;
  }

  .grid-item :deep(.el-card__body) {
    padding: 12px;
  }

  .card-header {
    font-size: 13px;
  }
}

@media (max-width: 480px) {
  .search-card :deep(.el-card__body) {
    padding: 10px 12px;
  }

  .tips {
    font-size: 11px;
    margin-top: 6px;
  }

  .grid-item :deep(.el-card__body) {
    padding: 10px;
  }
}

/* 滚动条样式 */
.grid-item :deep(.el-card__body)::-webkit-scrollbar {
  width: 4px;
}

.grid-item :deep(.el-card__body)::-webkit-scrollbar-track {
  background: #f1f1f1;
}

.grid-item :deep(.el-card__body)::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 2px;
}

.grid-item :deep(.el-card__body)::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>


