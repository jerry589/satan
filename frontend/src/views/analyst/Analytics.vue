<template>
  <div class="analyst-analytics-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>数据统计与分析 - 分析员</span>
          <div class="header-actions">
            <el-button
              type="primary"
              @click="refreshAll"
              :loading="loading.metrics || loading.list"
            >
              刷新
            </el-button>
            <el-button
              type="success"
              @click="handleExport"
              :loading="loading.export"
            >
              导出Excel
            </el-button>
          </div>
        </div>
      </template>

      <el-tabs v-model="activeTab" class="custom-tabs">
        <el-tab-pane name="dashboard">
          <template #label>
            <span class="custom-tab-label">
              <el-icon><Odometer /></el-icon>
              <span>数据面板</span>
            </span>
          </template>
          <div class="dashboard-filters">
            <el-input
              v-model="filters.q"
              placeholder="搜索目标/摘要"
              clearable
              @change="applyDashboardFilters"
            />
            <el-select
              v-model="filters.data_type"
              placeholder="数据类型"
              clearable
              @change="applyDashboardFilters"
            >
              <el-option
                v-for="opt in dataTypeOptions"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </el-select>
            <el-select
              v-model="filters.status"
              placeholder="审核状态"
              clearable
              @change="applyDashboardFilters"
            >
              <el-option label="待审核" value="pending" />
              <el-option label="已通过" value="approved" />
              <el-option label="已拒绝" value="rejected" />
            </el-select>
            <el-input
              v-model="filters.created_by"
              placeholder="提交人(用户名)"
              clearable
              @change="applyDashboardFilters"
            />
            <el-input-number
              v-model="metricsDays"
              :min="7"
              :max="366"
              controls-position="right"
              @change="applyDashboardFilters"
            />
            <el-date-picker
              v-model="filters.range"
              type="datetimerange"
              range-separator="~"
              start-placeholder="开始时间"
              end-placeholder="结束时间"
              value-format="YYYY-MM-DDTHH:mm:ss"
              @change="applyDashboardFilters"
            />
            <el-button
              type="primary"
              @click="applyDashboardFilters"
              :loading="loading.metrics"
            >
              应用
            </el-button>
            <el-button @click="resetDashboardFilters">重置</el-button>
          </div>
          <div class="dashboard-grid">
            <div class="stat-row">
              <el-card shadow="hover" class="stat-card card-blue">
                <div class="stat-content">
                  <div class="stat-icon-box">
                    <el-icon><DataLine /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-label">总数据</div>
                    <div class="stat-num">{{ metrics.summary.total }}</div>
                  </div>
                </div>
              </el-card>
              <el-card shadow="hover" class="stat-card card-orange">
                <div class="stat-content">
                  <div class="stat-icon-box">
                    <el-icon><Timer /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-label">待审核</div>
                    <div class="stat-num">{{ metrics.summary.pending }}</div>
                  </div>
                </div>
              </el-card>
              <el-card shadow="hover" class="stat-card card-green">
                <div class="stat-content">
                  <div class="stat-icon-box">
                    <el-icon><CircleCheck /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-label">已通过</div>
                    <div class="stat-num">{{ metrics.summary.approved }}</div>
                  </div>
                </div>
              </el-card>
              <el-card shadow="hover" class="stat-card card-red">
                <div class="stat-content">
                  <div class="stat-icon-box">
                    <el-icon><CircleClose /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-label">已拒绝</div>
                    <div class="stat-num">{{ metrics.summary.rejected }}</div>
                  </div>
                </div>
              </el-card>
            </div>

            <div class="panel-row">
              <el-card shadow="hover" class="panel-card">
                <template #header>
                  <div class="panel-header">
                    <span>
                      <el-icon class="panel-icon"><PieChart /></el-icon>
                      类型分布
                    </span>
                    <el-radio-group v-model="chartType.byType" size="small">
                      <el-radio-button label="pie">饼图</el-radio-button>
                      <el-radio-button label="bar">柱状图</el-radio-button>
                    </el-radio-group>
                  </div>
                </template>
                <div class="chart-area">
                  <el-skeleton :loading="loading.metrics" animated>
                    <template #template>
                      <el-skeleton-item class="chart-skeleton" variant="rect" />
                    </template>
                    <template #default>
                      <div v-if="byTypeSeries.length === 0" class="empty-block">
                        <el-empty description="暂无数据" />
                      </div>
                      <v-chart
                        v-else
                        class="echart"
                        :option="byTypeOption"
                        autoresize
                        @click="onByTypeChartClick"
                      />
                    </template>
                  </el-skeleton>
                </div>
              </el-card>

              <el-card shadow="hover" class="panel-card">
                <template #header>
                  <div class="panel-header">
                    <span>
                      <el-icon class="panel-icon"><TrendCharts /></el-icon>
                      趋势（近{{ metricsDays }}天）
                    </span>
                    <el-radio-group v-model="chartType.trend" size="small">
                      <el-radio-button label="line">折线</el-radio-button>
                      <el-radio-button label="bar">柱状</el-radio-button>
                    </el-radio-group>
                  </div>
                </template>
                <div class="chart-area">
                  <el-skeleton :loading="loading.metrics" animated>
                    <template #template>
                      <el-skeleton-item class="chart-skeleton" variant="rect" />
                    </template>
                    <template #default>
                      <div v-if="trendSeries.length === 0" class="empty-block">
                        <el-empty description="暂无数据" />
                      </div>
                      <v-chart
                        v-else
                        class="echart"
                        :option="trendOption"
                        autoresize
                        @click="onTrendChartClick"
                      />
                    </template>
                  </el-skeleton>
                </div>
              </el-card>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane name="list">
          <template #label>
            <span class="custom-tab-label">
              <el-icon><List /></el-icon>
              <span>数据列表</span>
            </span>
          </template>
          <div class="filters">
            <el-input
              v-model="filters.q"
              placeholder="搜索目标/摘要"
              clearable
              @change="applyFilters"
            />
            <el-select
              v-model="filters.data_type"
              placeholder="数据类型"
              clearable
              @change="applyFilters"
            >
              <el-option
                v-for="opt in dataTypeOptions"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </el-select>
            <el-select
              v-model="filters.status"
              placeholder="审核状态"
              clearable
              @change="applyFilters"
            >
              <el-option label="待审核" value="pending" />
              <el-option label="已通过" value="approved" />
              <el-option label="已拒绝" value="rejected" />
            </el-select>
            <el-input
              v-model="filters.created_by"
              placeholder="提交人(用户名)"
              clearable
              @change="applyFilters"
            />
            <el-date-picker
              v-model="filters.range"
              type="datetimerange"
              range-separator="~"
              start-placeholder="开始时间"
              end-placeholder="结束时间"
              value-format="YYYY-MM-DDTHH:mm:ss"
              @change="applyFilters"
            />
            <el-button
              type="primary"
              @click="applyFilters"
              :loading="loading.list"
              >查询</el-button
            >
            <el-button @click="resetFilters">重置</el-button>
          </div>

          <el-table :data="rows" height="520" v-loading="loading.list">
            <el-table-column prop="id" label="ID" width="90" />
            <el-table-column prop="data_type" label="类型" width="140">
              <template #default="{ row }">
                {{ formatDataType(row.data_type) }}
              </template>
            </el-table-column>
            <el-table-column prop="target" label="目标" min-width="200" />
            <el-table-column prop="summary" label="摘要" min-width="260" />
            <el-table-column
              prop="created_by.username"
              label="提交人"
              width="140"
            />
            <el-table-column prop="created_at" label="提交时间" width="180" />
            <el-table-column prop="status" label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="statusTagType(row.status)">{{
                  statusLabel(row.status)
                }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="240" fixed="right">
              <template #default="{ row }">
                <el-button size="small" @click="openDetail(row)"
                  >详情</el-button
                >
                <el-button
                  size="small"
                  type="success"
                  :disabled="row.status === 'approved'"
                  @click="openReview(row, 'approved')"
                >
                  通过
                </el-button>
                <el-button
                  size="small"
                  type="danger"
                  :disabled="row.status === 'rejected'"
                  @click="openReview(row, 'rejected')"
                >
                  拒绝
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination">
            <el-pagination
              v-model:current-page="pagination.page"
              v-model:page-size="pagination.page_size"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              :total="pagination.total"
              @size-change="handlePageSize"
              @current-change="handlePage"
            />
          </div>
        </el-tab-pane>

        <el-tab-pane name="compare">
          <template #label>
            <span class="custom-tab-label">
              <el-icon><Histogram /></el-icon>
              <span>对比分析</span>
            </span>
          </template>
          <div class="compare-box">
            <el-card shadow="never" class="compare-card">
              <template #header>
                <div class="panel-header">
                  <span>同比/环比对比（按时间窗）</span>
                </div>
              </template>
              <div class="compare-controls">
                <el-date-picker
                  v-model="compare.range"
                  type="datetimerange"
                  range-separator="~"
                  start-placeholder="当前窗口开始"
                  end-placeholder="当前窗口结束"
                  value-format="YYYY-MM-DDTHH:mm:ss"
                />
                <el-button-group>
                  <el-button @click="setCompareDays(7)">近7天</el-button>
                  <el-button @click="setCompareDays(14)">近14天</el-button>
                  <el-button @click="setCompareDays(30)">近30天</el-button>
                </el-button-group>
                <el-button
                  type="primary"
                  @click="runCompare"
                  :loading="loading.compare"
                  >计算</el-button
                >
              </div>
              <div v-if="compareResult" class="compare-result">
                <div class="compare-charts">
                  <v-chart
                    class="echart"
                    :option="compareChartOption"
                    autoresize
                  />
                </div>
                <el-table :data="compareRows" style="width: 100%" border>
                  <el-table-column prop="metric" label="指标" width="120" />
                  <el-table-column
                    prop="current"
                    label="当前窗口"
                    align="center"
                  >
                    <template #header>
                      <span>当前窗口</span>
                      <br />
                      <span class="sub-header-date">{{
                        formatDateRange(compare.range)
                      }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column prop="mom" label="环比 (MoM)" align="center">
                    <template #default="{ row }">
                      <span :class="getValueClass(row.momVal)">{{
                        row.mom
                      }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column prop="yoy" label="同比 (YoY)" align="center">
                    <template #default="{ row }">
                      <span :class="getValueClass(row.yoyVal)">{{
                        row.yoy
                      }}</span>
                    </template>
                  </el-table-column>
                </el-table>
              </div>
              <div v-else class="empty-block">
                <el-empty description="点击计算生成对比结果" />
              </div>
            </el-card>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="detail.visible" title="数据详情" width="860px">
      <div v-if="detail.item" class="detail-body">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="ID">{{
            detail.item.id
          }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{
            formatDataType(detail.item.data_type)
          }}</el-descriptions-item>
          <el-descriptions-item label="目标">{{
            detail.item.target
          }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{
            statusLabel(detail.item.status)
          }}</el-descriptions-item>
          <el-descriptions-item label="提交人">{{
            detail.item.created_by.username
          }}</el-descriptions-item>
          <el-descriptions-item label="提交时间">{{
            detail.item.created_at
          }}</el-descriptions-item>
          <el-descriptions-item label="审核人">{{
            detail.item.reviewed_by.username
          }}</el-descriptions-item>
          <el-descriptions-item label="审核时间">{{
            detail.item.reviewed_at
          }}</el-descriptions-item>
          <el-descriptions-item label="摘要" :span="2">{{
            detail.item.summary
          }}</el-descriptions-item>
          <el-descriptions-item label="审核备注" :span="2">{{
            detail.item.review_note
          }}</el-descriptions-item>
        </el-descriptions>
        <div class="payload">
          <div class="payload-title">数据载荷</div>
          <pre class="payload-pre">{{ pretty(detail.item.payload) }}</pre>
        </div>
      </div>
      <template #footer>
        <el-button @click="detail.visible = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="review.visible" title="审核" width="520px">
      <el-form :model="review.form" label-width="90px">
        <el-form-item label="动作">
          <el-tag
            :type="review.form.status === 'approved' ? 'success' : 'danger'"
          >
            {{ review.form.status === "approved" ? "通过" : "拒绝" }}
          </el-tag>
        </el-form-item>
        <el-form-item label="备注">
          <el-input
            v-model="review.form.note"
            type="textarea"
            :rows="4"
            placeholder="可选"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="review.visible = false">取消</el-button>
        <el-button
          type="primary"
          @click="submitReview"
          :loading="loading.review"
          >提交</el-button
        >
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import {
  computed,
  onActivated,
  onDeactivated,
  onMounted,
  onUnmounted,
  reactive,
  ref,
  watch,
} from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  DataLine,
  Timer,
  CircleCheck,
  CircleClose,
  Download,
  Refresh,
  Search,
  TrendCharts,
  PieChart,
  Odometer,
  List,
  Histogram,
} from "@element-plus/icons-vue";
import {
  getMetrics,
  listData,
  reviewData,
  exportData,
} from "@/services/analyst";

const activeTab = ref("dashboard");

const loading = reactive({
  metrics: false,
  list: false,
  export: false,
  review: false,
  compare: false,
});

const metricsDays = ref(14);
const metrics = reactive({
  summary: { total: 0, pending: 0, approved: 0, rejected: 0 },
  by_type: [],
  trend: [],
});

const DATA_TYPE_MAP = {
  whois_query: "Whois信息",
  subdomain_scan: "子域名",
  port_scan: "端口扫描",
  techstack: "技术栈",
  fingerprint: "指纹识别",
  vuln_scan: "漏洞扫描",
  dir_scan: "目录扫描",
  host_discovery: "主机发现",
  web_fingerprint: "Web指纹",
  waf_detection: "WAF检测",
  nuclei_scan: "Nuclei扫描",
};

function formatDataType(t) {
  return DATA_TYPE_MAP[t] || t;
}

const dataTypeOptions = computed(() => {
  const arr = (metrics.by_type || []).map((x) => x.data_type).filter(Boolean);
  const unique = Array.from(new Set(arr));
  return unique.map((t) => ({ label: formatDataType(t), value: t }));
});

const chartType = reactive({
  byType: "pie",
  trend: "line",
});

function pad2(n) {
  return String(n).padStart(2, "0");
}

function formatLocalDate(d) {
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}

function formatLocalDateTime(d) {
  return `${formatLocalDate(d)}T${pad2(d.getHours())}:${pad2(
    d.getMinutes()
  )}:${pad2(d.getSeconds())}`;
}

function parseLocalDateTime(s) {
  if (!s) return null;
  const d = new Date(s);
  if (Number.isNaN(d.getTime())) return null;
  return d;
}

function startOfDay(d) {
  const x = new Date(d);
  x.setHours(0, 0, 0, 0);
  return x;
}

function endOfDay(d) {
  const x = new Date(d);
  x.setHours(23, 59, 59, 0);
  return x;
}

const trendRange = computed(() => {
  if (Array.isArray(filters.range) && filters.range.length === 2) {
    const start = parseLocalDateTime(filters.range[0]);
    const end = parseLocalDateTime(filters.range[1]);
    if (start && end) return { start, end };
  }
  const end = new Date();
  const start = new Date();
  start.setDate(end.getDate() - (Number(metricsDays.value) - 1));
  return { start, end };
});

const byTypeSeries = computed(() => {
  const items = metrics.by_type || [];
  return items
    .map((x) => ({
      name: formatDataType(x.data_type),
      value: Number(x.count || 0),
      dataType: x.data_type,
    }))
    .filter((x) => x.name);
});

const trendSeries = computed(() => {
  const items = metrics.trend || [];
  if (!items.length) return [];

  const { start, end } = trendRange.value;
  const startD = startOfDay(start);
  const endD = startOfDay(end);
  const map = new Map(
    items.map((x) => [String(x.day || ""), Number(x.count || 0)])
  );

  const out = [];
  for (
    let d = new Date(startD);
    d.getTime() <= endD.getTime();
    d.setDate(d.getDate() + 1)
  ) {
    const day = formatLocalDate(d);
    out.push({ day, count: map.get(day) || 0 });
  }
  return out;
});

const byTypeOption = computed(() => {
  const data = byTypeSeries.value;
  if (chartType.byType === "bar") {
    const names = data.map((x) => x.name);
    const values = data;
    return {
      tooltip: { trigger: "axis" },
      toolbox: { feature: { saveAsImage: {}, restore: {} } },
      grid: { left: 40, right: 20, top: 20, bottom: 50 },
      xAxis: { type: "category", data: names, axisLabel: { rotate: 25 } },
      yAxis: { type: "value" },
      dataZoom: [
        { type: "inside", xAxisIndex: 0 },
        { type: "slider", xAxisIndex: 0, height: 16, bottom: 10 },
      ],
      series: [{ name: "数量", type: "bar", data: values, barMaxWidth: 40 }],
    };
  }
  return {
    tooltip: { trigger: "item" },
    legend: { top: 10, left: "center" },
    toolbox: { feature: { saveAsImage: {}, restore: {} } },
    series: [
      {
        type: "pie",
        radius: ["35%", "70%"],
        center: ["50%", "56%"],
        data,
        label: { formatter: "{b}: {c} ({d}%)" },
      },
    ],
  };
});

const trendOption = computed(() => {
  const data = trendSeries.value;
  const x = data.map((x) => x.day);
  const y = data.map((x) => x.count);
  const isLine = chartType.trend === "line";
  return {
    tooltip: { trigger: "axis" },
    toolbox: { feature: { dataZoom: {}, saveAsImage: {}, restore: {} } },
    grid: { left: 40, right: 20, top: 20, bottom: 50 },
    xAxis: { type: "category", data: x, axisLabel: { rotate: 25 } },
    yAxis: { type: "value" },
    dataZoom: [
      { type: "inside", xAxisIndex: 0 },
      { type: "slider", xAxisIndex: 0, height: 16, bottom: 10 },
    ],
    series: [
      {
        name: "数量",
        type: isLine ? "line" : "bar",
        data: y,
        smooth: isLine,
        areaStyle: isLine ? {} : undefined,
        symbolSize: 6,
      },
    ],
  };
});

const filters = reactive({
  q: "",
  data_type: "",
  status: "",
  created_by: "",
  range: null,
});

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0,
});

const rows = ref([]);

const detail = reactive({
  visible: false,
  item: null,
});

const review = reactive({
  visible: false,
  id: null,
  form: { status: "approved", note: "" },
});

const compare = reactive({
  range: null,
});

const compareResult = ref(null);

const compareRows = computed(() => {
  const r = compareResult.value;
  if (!r) return [];
  const current = r.current || {};
  const mom = r.mom || {};
  const yoy = r.yoy || {};
  const toNum = (v) => Number(v || 0);
  const fmt = (delta, base) => {
    const d = toNum(delta);
    const b = toNum(base);
    const sign = d > 0 ? "+" : "";
    const pct = b ? `${((d / b) * 100).toFixed(1)}%` : "-";
    return `${sign}${d} (${pct})`;
  };
  return [
    {
      metric: "总数",
      current: toNum(current.total),
      mom: fmt(toNum(current.total) - toNum(mom.total), toNum(mom.total)),
      momVal: toNum(current.total) - toNum(mom.total),
      yoy: fmt(toNum(current.total) - toNum(yoy.total), toNum(yoy.total)),
      yoyVal: toNum(current.total) - toNum(yoy.total),
    },
    {
      metric: "待审核",
      current: toNum(current.pending),
      mom: fmt(toNum(current.pending) - toNum(mom.pending), toNum(mom.pending)),
      momVal: toNum(current.pending) - toNum(mom.pending),
      yoy: fmt(toNum(current.pending) - toNum(yoy.pending), toNum(yoy.pending)),
      yoyVal: toNum(current.pending) - toNum(yoy.pending),
    },
    {
      metric: "已通过",
      current: toNum(current.approved),
      mom: fmt(
        toNum(current.approved) - toNum(mom.approved),
        toNum(mom.approved)
      ),
      momVal: toNum(current.approved) - toNum(mom.approved),
      yoy: fmt(
        toNum(current.approved) - toNum(yoy.approved),
        toNum(yoy.approved)
      ),
      yoyVal: toNum(current.approved) - toNum(yoy.approved),
    },
    {
      metric: "已拒绝",
      current: toNum(current.rejected),
      mom: fmt(
        toNum(current.rejected) - toNum(mom.rejected),
        toNum(mom.rejected)
      ),
      momVal: toNum(current.rejected) - toNum(mom.rejected),
      yoy: fmt(
        toNum(current.rejected) - toNum(yoy.rejected),
        toNum(yoy.rejected)
      ),
      yoyVal: toNum(current.rejected) - toNum(yoy.rejected),
    },
  ];
});

const compareChartOption = computed(() => {
  const r = compareResult.value;
  if (!r) return {};

  const metrics = ["总数", "待审核", "已通过", "已拒绝"];
  const currentData = [
    r.current?.total || 0,
    r.current?.pending || 0,
    r.current?.approved || 0,
    r.current?.rejected || 0,
  ];
  const momData = [
    r.mom?.total || 0,
    r.mom?.pending || 0,
    r.mom?.approved || 0,
    r.mom?.rejected || 0,
  ];
  const yoyData = [
    r.yoy?.total || 0,
    r.yoy?.pending || 0,
    r.yoy?.approved || 0,
    r.yoy?.rejected || 0,
  ];

  return {
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    legend: { data: ["当前窗口", "环比周期", "同比周期"], bottom: 0 },
    grid: {
      left: "3%",
      right: "4%",
      bottom: "10%",
      top: "3%",
      containLabel: true,
    },
    xAxis: { type: "value" },
    yAxis: { type: "category", data: metrics },
    series: [
      {
        name: "当前窗口",
        type: "bar",
        data: currentData,
        itemStyle: { color: "#409eff" },
      },
      {
        name: "环比周期",
        type: "bar",
        data: momData,
        itemStyle: { color: "#e6a23c" },
      },
      {
        name: "同比周期",
        type: "bar",
        data: yoyData,
        itemStyle: { color: "#909399" },
      },
    ],
  };
});

function formatDateRange(range) {
  if (!Array.isArray(range) || range.length !== 2) return "";
  const start = range[0].split("T")[0];
  const end = range[1].split("T")[0];
  return `${start} ~ ${end}`;
}

function getValueClass(val) {
  if (val > 0) return "text-success";
  if (val < 0) return "text-danger";
  return "text-info";
}

function statusLabel(s) {
  if (s === "pending") return "待审核";
  if (s === "approved") return "已通过";
  if (s === "rejected") return "已拒绝";
  return s || "-";
}

function statusTagType(s) {
  if (s === "pending") return "warning";
  if (s === "approved") return "success";
  if (s === "rejected") return "danger";
  return "info";
}

function pretty(obj) {
  try {
    return JSON.stringify(obj, null, 2);
  } catch {
    return String(obj);
  }
}

function buildMetricsQuery() {
  let start = "";
  let end = "";
  if (Array.isArray(filters.range) && filters.range.length === 2) {
    start = filters.range[0];
    end = filters.range[1];
  }
  return {
    days: metricsDays.value,
    q: filters.q,
    data_type: filters.data_type,
    status: filters.status,
    created_by: filters.created_by,
    start,
    end,
  };
}

async function loadMetrics(silent = false) {
  if (!silent) loading.metrics = true;
  try {
    const res = await getMetrics(buildMetricsQuery());
    const data = res?.data || {};
    metrics.summary = data.summary || {
      total: 0,
      pending: 0,
      approved: 0,
      rejected: 0,
    };
    metrics.by_type = data.by_type || [];
    metrics.trend = data.trend || [];
  } catch (e) {
    ElMessage.error(String(e?.message || e));
  } finally {
    if (!silent) loading.metrics = false;
  }
}

function applyDashboardFilters() {
  loadMetrics();
}

function resetDashboardFilters() {
  filters.q = "";
  filters.data_type = "";
  filters.status = "";
  filters.created_by = "";
  filters.range = null;
  metricsDays.value = 14;
  loadMetrics();
  if (activeTab.value === "list") loadList();
}

function onByTypeChartClick(params) {
  const t = params?.data?.dataType;
  if (!t) return;
  filters.data_type = String(t);
  activeTab.value = "list";
  applyFilters();
}

function onTrendChartClick(params) {
  const day = params?.name;
  if (!day) return;
  const start = parseLocalDateTime(`${day}T00:00:00`);
  const end = parseLocalDateTime(`${day}T23:59:59`);
  if (!start || !end) return;
  filters.range = [formatLocalDateTime(start), formatLocalDateTime(end)];
  activeTab.value = "list";
  applyFilters();
}

function buildListQuery() {
  let start = "";
  let end = "";
  if (Array.isArray(filters.range) && filters.range.length === 2) {
    start = filters.range[0];
    end = filters.range[1];
  }
  return {
    q: filters.q,
    data_type: filters.data_type,
    status: filters.status,
    created_by: filters.created_by,
    start,
    end,
    page: pagination.page,
    page_size: pagination.page_size,
  };
}

async function loadList(silent = false) {
  if (!silent) loading.list = true;
  try {
    const res = await listData(buildListQuery());
    const data = res?.data || {};
    rows.value = data.items || [];
    pagination.total = data.pagination?.total || 0;
  } catch (e) {
    ElMessage.error(String(e?.message || e));
  } finally {
    if (!silent) loading.list = false;
  }
}

function applyFilters() {
  pagination.page = 1;
  loadList();
}

function resetFilters() {
  filters.q = "";
  filters.data_type = "";
  filters.status = "";
  filters.created_by = "";
  filters.range = null;
  pagination.page = 1;
  loadList();
}

function handlePage(p) {
  pagination.page = p;
  loadList();
}

function handlePageSize(s) {
  pagination.page_size = s;
  pagination.page = 1;
  loadList();
}

function openDetail(row) {
  detail.item = row;
  detail.visible = true;
}

function openReview(row, status) {
  review.id = row.id;
  review.form.status = status;
  review.form.note = "";
  review.visible = true;
}

async function submitReview() {
  if (!review.id) return;
  loading.review = true;
  try {
    await reviewData(review.id, {
      status: review.form.status,
      note: review.form.note,
    });
    review.visible = false;
    ElMessage.success("已提交审核结果");
    await Promise.all([loadMetrics(), loadList()]);
  } catch (e) {
    ElMessage.error(String(e?.message || e));
  } finally {
    loading.review = false;
  }
}

async function handleExport() {
  loading.export = true;
  try {
    const q = buildListQuery();
    delete q.page;
    delete q.page_size;
    q.export_format = "xlsx";
    const { blob, filename, total, byType } = await exportData(q);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || "analyst_export.xlsx";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    const typeLines = Object.entries(byType || {})
      .map(([k, v]) => `- ${k}: ${v}`)
      .join("\n");
    await ElMessageBox.alert(
      `文件名：${filename || "analyst_export.xlsx"}\n导出总条数：${total || 0}${typeLines ? `\n分类型统计：\n${typeLines}` : ""}`,
      "导出完成",
      { confirmButtonText: "我知道了" }
    );
    ElMessage.success("导出成功");
  } catch (e) {
    ElMessage.error(String(e?.message || e));
  } finally {
    loading.export = false;
  }
}

async function refreshAll() {
  await Promise.all([loadMetrics(), loadList()]);
}

function setCompareDays(days) {
  const end = endOfDay(new Date());
  const start = startOfDay(new Date());
  start.setDate(end.getDate() - (Number(days) - 1));
  compare.range = [formatLocalDateTime(start), formatLocalDateTime(end)];
}

async function runCompare() {
  loading.compare = true;
  try {
    if (!Array.isArray(compare.range) || compare.range.length !== 2) {
      setCompareDays(14);
    }
    const startStr = compare.range?.[0] || "";
    const endStr = compare.range?.[1] || "";
    const startDt = parseLocalDateTime(startStr);
    const endDt = parseLocalDateTime(endStr);
    if (!startDt || !endDt) throw new Error("请选择有效的时间窗");

    const startTs = startDt.getTime();
    const endTs = endDt.getTime();
    if (endTs <= startTs) throw new Error("时间窗结束必须晚于开始");

    const duration = endTs - startTs;
    const momStart = new Date(startTs - duration - 1);
    const momEnd = new Date(startTs - 1);
    const yoyStart = new Date(startTs - 365 * 24 * 3600 * 1000);
    const yoyEnd = new Date(endTs - 365 * 24 * 3600 * 1000);

    const base = {
      q: filters.q,
      data_type: filters.data_type,
      status: filters.status,
      created_by: filters.created_by,
    };

    const [currentRes, momRes, yoyRes] = await Promise.all([
      getMetrics({ ...base, start: startStr, end: endStr }),
      getMetrics({
        ...base,
        start: formatLocalDateTime(momStart),
        end: formatLocalDateTime(momEnd),
      }),
      getMetrics({
        ...base,
        start: formatLocalDateTime(yoyStart),
        end: formatLocalDateTime(yoyEnd),
      }),
    ]);

    compareResult.value = {
      current: currentRes?.data?.summary || {},
      mom: momRes?.data?.summary || {},
      yoy: yoyRes?.data?.summary || {},
    };
  } catch (e) {
    ElMessage.error(String(e?.message || e));
  } finally {
    loading.compare = false;
  }
}

let timer = null;
function startTimer() {
  if (timer) clearInterval(timer);
  timer = setInterval(() => {
    if (activeTab.value === "dashboard") loadMetrics(true);
    if (activeTab.value === "list") loadList(true);
  }, 5000);
}

function stopTimer() {
  if (timer) clearInterval(timer);
  timer = null;
}

onMounted(async () => {
  await refreshAll();
  startTimer();
});

onActivated(() => {
  startTimer();
});

onDeactivated(() => {
  stopTimer();
});

onUnmounted(() => {
  stopTimer();
});

watch(activeTab, (v) => {
  if (v === "dashboard") loadMetrics();
  if (v === "list") loadList();
  if (v === "compare") {
    if (!compare.range) setCompareDays(7);
    if (!compareResult.value) runCompare();
  }
});
</script>

<style scoped>
.analyst-analytics-page {
  padding: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.analyst-analytics-page :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-bottom: 1px solid #e4e7ed;
  margin-bottom: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
}

.analyst-analytics-page :deep(.el-card__body) {
  padding: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.custom-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.custom-tabs :deep(.el-tabs__header) {
  margin: 0;
  padding: 0 20px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
}

.custom-tabs :deep(.el-tabs__nav-wrap::after) {
  height: 1px;
}

.custom-tabs :deep(.el-tabs__item) {
  height: 48px;
  line-height: 48px;
  font-size: 15px;
  color: #606266;
  transition: all 0.3s;
}

.custom-tabs :deep(.el-tabs__item.is-active) {
  font-weight: 600;
  color: #409eff;
}

.custom-tab-label {
  display: flex;
  align-items: center;
  gap: 6px;
}

.custom-tab-label .el-icon {
  font-size: 16px;
  margin-top: -2px;
}

.custom-tabs :deep(.el-tabs__content) {
  flex: 1;
  overflow: auto;
  padding: 20px;
  background-color: #f6f8f9;
}

.dashboard-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.stat-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.stat-card {
  border: none;
  border-radius: 8px;
  transition: all 0.3s ease;
  overflow: hidden;
}

.stat-card:hover {
  transform: translateY(-2px);
}

.stat-content {
  display: flex;
  align-items: center;
  padding: 20px;
}

.stat-icon-box {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 16px;
  font-size: 24px;
}

.stat-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 4px;
}

.stat-num {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
}
.card-blue .stat-icon-box {
  background: rgba(64, 158, 255, 0.1);
  color: #409eff;
}

.card-orange .stat-icon-box {
  background: rgba(230, 162, 60, 0.1);
  color: #e6a23c;
}

.card-green .stat-icon-box {
  background: rgba(103, 194, 58, 0.1);
  color: #67c23a;
}

.card-red .stat-icon-box {
  background: rgba(245, 108, 108, 0.1);
  color: #f56c6c;
}

.panel-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.panel-card {
  border: none;
  border-radius: 8px;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.panel-header span {
  display: flex;
  align-items: center;
  font-weight: 600;
  font-size: 16px;
  color: #303133;
}

.panel-icon {
  margin-right: 8px;
  font-size: 18px;
  color: #409eff;
}

.bars,
.trend {
  min-height: 260px;
}

.bar-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 10px 0;
}

.bar-row {
  display: grid;
  grid-template-columns: 160px 1fr 60px;
  align-items: center;
  gap: 12px;
}

.bar-label {
  color: #606266;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.bar-track {
  height: 8px;
  background: #ebeef5;
  border-radius: 4px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #409eff, #36cfc9);
  border-radius: 4px;
  transition: width 0.6s ease;
}

.bar-value {
  text-align: right;
  font-size: 13px;
  color: #606266;
  font-family: monospace;
}

.trend-bars {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  height: 240px;
  padding: 20px 0 0;
}

.trend-col {
  flex: 1;
  min-width: 14px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.trend-bar {
  width: 100%;
  background: linear-gradient(180deg, #409eff 0%, rgba(64, 158, 255, 0.2) 100%);
  border-radius: 4px 4px 0 0;
  transition: height 0.6s ease;
}

.trend-bar:hover {
  background: linear-gradient(
    180deg,
    #66b1ff 0%,
    rgba(102, 177, 255, 0.3) 100%
  );
}

.trend-day {
  font-size: 12px;
  color: #909399;
  transform: none;
}

.dashboard-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin: 12px 0 16px;
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
}

.dashboard-filters .el-input,
.dashboard-filters .el-select {
  width: 180px;
}

.dashboard-filters .el-date-editor {
  width: 340px;
}

.chart-area {
  height: 320px;
}

.chart-skeleton {
  height: 320px;
  width: 100%;
}

.echart {
  height: 320px;
  width: 100%;
}

.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
}

.filters .el-input,
.filters .el-select {
  width: 180px;
}

.filters .el-date-editor {
  width: 320px;
}

.pagination {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
}

.detail-body {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.payload {
  border: 1px solid var(--border-color);
  border-radius: 6px;
  overflow: hidden;
}

.payload-title {
  padding: 10px 12px;
  font-size: 13px;
  color: var(--text-primary);
  background: var(--card-header-bg);
  border-bottom: 1px solid var(--border-color);
}

.payload-pre {
  margin: 0;
  padding: 12px;
  max-height: 360px;
  overflow: auto;
  font-size: 12px;
  background: #0b1220;
  color: #e5e7eb;
}

.compare-box {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.compare-card {
  flex: 1;
  display: flex;
  flex-direction: column;
  border: none !important;
  box-shadow: none !important;
}

.compare-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 20px !important;
}

.compare-result {
  margin-top: 12px;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.compare-charts {
  height: 350px;
  width: 100%;
  flex-shrink: 0;
}

.text-success {
  color: #67c23a;
  font-weight: bold;
}
.text-danger {
  color: #f56c6c;
  font-weight: bold;
}
.text-info {
  color: #909399;
}
.sub-header-date {
  font-size: 12px;
  color: #909399;
  font-weight: normal;
}

.loading-block,
.empty-block {
  padding: 8px 0;
}

@media (max-width: 1200px) {
  .stat-row {
    grid-template-columns: repeat(2, 1fr);
  }
  .panel-row {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .stat-row {
    grid-template-columns: 1fr;
  }
  .filters .el-input,
  .filters .el-select,
  .filters .el-date-editor {
    width: 100%;
  }
}
</style>
