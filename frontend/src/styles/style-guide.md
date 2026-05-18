# SATAN2 前端项目统一样式指南

## 设计原则

### 1. 简约大气
- 去除多余的装饰元素，专注于功能性
- 充分利用屏幕空间，避免浪费
- 使用简洁的线条和形状，保持界面清爽

### 2. 空间利用
- 最大化利用可用空间，减少不必要的边距
- 采用全屏布局，让内容占据主要区域
- 合理安排元素密度，提高信息展示效率

### 3. 一致性
- 所有组件和页面保持统一的视觉风格
- 使用一致的颜色、字体、间距和交互模式
- 确保用户体验的连贯性

### 4. 响应式设计
- 适配不同屏幕尺寸和设备
- 保证在移动端和桌面端的良好体验
- 使用弹性布局和相对单位

## 布局规范

### 页面容器
- 全屏布局：充分利用整个视口空间
- 无外边距：padding: 0
- 高度：100vh（全屏高度）
- 采用 flex 布局，垂直方向排列

### 响应式断点
- 桌面端：> 1024px
- 平板端：768px - 1024px
- 移动端：< 768px
- 小屏移动端：< 480px

## 组件样式规范

### el-card 卡片
```css
.el-card {
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-bottom: 1px solid #e4e7ed;
  margin-bottom: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
}

.el-card__header {
  padding: 16px 24px;
  border-bottom: 1px solid #f0f0f0;
  background: #fafafa;
}

.el-card__body {
  padding: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
}
```

### el-button 按钮
```css
.el-button {
  border-radius: 3px;
  font-size: 13px;
  padding: 6px 12px;
}
```

### el-table 表格
```css
.el-table {
  border-radius: 0;
  box-shadow: none;
}

.el-table th {
  background-color: #f8f9fa;
  font-weight: 500;
  color: #303133;
  font-size: 13px;
}

.el-table td {
  border-bottom: 1px solid #f0f0f0;
  font-size: 13px;
}
```

### el-form 表单
```css
.el-form-item {
  margin-bottom: 16px;
}

.el-form-item__label {
  font-weight: 500;
  color: #606266;
  font-size: 13px;
}

.el-input__inner {
  border-radius: 3px;
  border: 1px solid #dcdfe6;
  font-size: 13px;
}
```

## 颜色规范

### 主色调
- **主要蓝色**: #409eff
- **成功绿色**: #67c23a
- **警告橙色**: #e6a23c
- **危险红色**: #f56c6c

### 中性色
- **主要文字**: #303133
- **常规文字**: #606266
- **次要文字**: #909399

### 背景色
- **页面背景**: #ffffff
- **头部背景**: #fafafa
- **边框颜色**: #e4e7ed

## 动画效果

### 简化动画
- 减少不必要的动画效果
- 保持界面响应的流畅性
- 避免过度的视觉干扰

### 基本过渡
```css
.transition {
  transition: all 0.2s ease;
}
```

## 间距规范

### 简化间距
- **小间距**: 8px
- **中间距**: 16px
- **大间距**: 24px

### 组件间距
- 表单项间距：16px
- 按钮间距：8px

## 字体规范

### 字体大小
- **标题**: 14px
- **正文**: 13px
- **辅助文字**: 12px

### 字体权重
- **中等**: 500
- **常规**: 400

## 最佳实践

1. **简约大气**: 去除多余装饰，专注功能
2. **充分利用空间**: 最大化利用屏幕空间
3. **保持一致性**: 所有页面使用相同的设计模式
4. **响应式设计**: 确保在所有设备上的良好体验
5. **性能优先**: 避免过度的动画和效果

## 更新记录

- **v1.0** (2024): 初始版本，定义基础设计规范
- 后续版本将根据项目需求持续更新和完善

---

*本样式指南将随着项目的发展持续更新，请开发团队严格遵循以确保界面的一致性。*