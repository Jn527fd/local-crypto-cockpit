const coinSearch = document.querySelector("#coinSearch");
const selectedCoinId = document.querySelector("#selectedCoinId");
const coinResults = document.querySelector("#coinResults");
const refreshInterval = document.querySelector("#refreshInterval");
const refreshNow = document.querySelector("#refreshNow");
const statusBadge = document.querySelector("#status");
const profileSelect = document.querySelector("#profileSelect");
const newProfileName = document.querySelector("#newProfileName");
const createProfile = document.querySelector("#createProfile");
const profileState = document.querySelector("#profileState");
const portfolioState = document.querySelector("#portfolioState");
const portfolioValue = document.querySelector("#portfolioValue");
const portfolioPnl = document.querySelector("#portfolioPnl");
const portfolioPnlDetail = document.querySelector("#portfolioPnlDetail");
const portfolioAllocation = document.querySelector("#portfolioAllocation");
const portfolioWatchlist = document.querySelector("#portfolioWatchlist");
const portfolioAlerts = document.querySelector("#portfolioAlerts");
const holdingQuantity = document.querySelector("#holdingQuantity");
const holdingAverageCost = document.querySelector("#holdingAverageCost");
const saveHolding = document.querySelector("#saveHolding");
const portfolioHoldings = document.querySelector("#portfolioHoldings");
const portfolioTransactions = document.querySelector("#portfolioTransactions");
const briefingState = document.querySelector("#briefingState");
const briefingHeadline = document.querySelector("#briefingHeadline");
const briefingPrice = document.querySelector("#briefingPrice");
const briefingTrend = document.querySelector("#briefingTrend");
const briefingRisk = document.querySelector("#briefingRisk");
const briefingAlerts = document.querySelector("#briefingAlerts");
const briefingConfidence = document.querySelector("#briefingConfidence");
const tabButtons = Array.from(document.querySelectorAll(".tab-button"));
const tabPanels = Array.from(document.querySelectorAll("[data-tab-panel]"));
const selectedCoin = document.querySelector("#selectedCoin");
const currentPrice = document.querySelector("#currentPrice");
const dailyChange = document.querySelector("#dailyChange");
const updatedAt = document.querySelector("#updatedAt");
const recentPrices = document.querySelector("#recentPrices");
const watchlistState = document.querySelector("#watchlistState");
const addCurrentCoin = document.querySelector("#addCurrentCoin");
const watchlistRows = document.querySelector("#watchlistRows");
const alertState = document.querySelector("#alertState");
const alertType = document.querySelector("#alertType");
const alertThreshold = document.querySelector("#alertThreshold");
const addAlert = document.querySelector("#addAlert");
const clearAlerts = document.querySelector("#clearAlerts");
const alertRules = document.querySelector("#alertRules");
const alertEvents = document.querySelector("#alertEvents");
const pointCount = document.querySelector("#pointCount");
const priceChart = document.querySelector("#priceChart");
const chartContext = priceChart.getContext("2d");
const rangeButtons = Array.from(document.querySelectorAll(".range-button"));
const chartComparison = document.querySelector("#chartComparison");
const chartZoomOut = document.querySelector("#chartZoomOut");
const chartZoomIn = document.querySelector("#chartZoomIn");
const chartResetZoom = document.querySelector("#chartResetZoom");
const chartScrubber = document.querySelector("#chartScrubber");
const chartStatus = document.querySelector("#chartStatus");
const chartSummary = document.querySelector("#chartSummary");
const chartTooltip = document.querySelector("#chartTooltip");
const chartAnnotations = document.querySelector("#chartAnnotations");
const predictionState = document.querySelector("#predictionState");
const trainingEpochs = document.querySelector("#trainingEpochs");
const trainLstm = document.querySelector("#trainLstm");
const trainingStatus = document.querySelector("#trainingStatus");
const lstmPrediction = document.querySelector("#lstmPrediction");
const lstmDetail = document.querySelector("#lstmDetail");
const classifierPrediction = document.querySelector("#classifierPrediction");
const classifierDetail = document.querySelector("#classifierDetail");
const modelMetricsState = document.querySelector("#modelMetricsState");
const classifierMetric = document.querySelector("#classifierMetric");
const classifierMetricDetail = document.querySelector("#classifierMetricDetail");
const lstmMetric = document.querySelector("#lstmMetric");
const lstmMetricDetail = document.querySelector("#lstmMetricDetail");
const confidenceMetric = document.querySelector("#confidenceMetric");
const predictionLog = document.querySelector("#predictionLog");
const exportPrices = document.querySelector("#exportPrices");
const exportGuesses = document.querySelector("#exportGuesses");
const exportPredictions = document.querySelector("#exportPredictions");
const exportGames = document.querySelector("#exportGames");
const exportReport = document.querySelector("#exportReport");
const backtestState = document.querySelector("#backtestState");
const backtestStrategy = document.querySelector("#backtestStrategy");
const backtestCash = document.querySelector("#backtestCash");
const backtestCoins = document.querySelector("#backtestCoins");
const runBacktest = document.querySelector("#runBacktest");
const backtestWinRate = document.querySelector("#backtestWinRate");
const backtestWinDetail = document.querySelector("#backtestWinDetail");
const backtestProfit = document.querySelector("#backtestProfit");
const backtestTradeDetail = document.querySelector("#backtestTradeDetail");
const backtestDrawdown = document.querySelector("#backtestDrawdown");
const backtestLog = document.querySelector("#backtestLog");
const guessState = document.querySelector("#guessState");
const guessUp = document.querySelector("#guessUp");
const guessDown = document.querySelector("#guessDown");
const userAccuracy = document.querySelector("#userAccuracy");
const modelAccuracy = document.querySelector("#modelAccuracy");
const accuracyLog = document.querySelector("#accuracyLog");
const gameState = document.querySelector("#gameState");
const gameStrategy = document.querySelector("#gameStrategy");
const startingCash = document.querySelector("#startingCash");
const startingCoins = document.querySelector("#startingCoins");
const startGame = document.querySelector("#startGame");
const stopGame = document.querySelector("#stopGame");
const buyAmount = document.querySelector("#buyAmount");
const sellAmount = document.querySelector("#sellAmount");
const buyButton = document.querySelector("#buyButton");
const sellButton = document.querySelector("#sellButton");
const userGameValue = document.querySelector("#userGameValue");
const userGameDetail = document.querySelector("#userGameDetail");
const modelGameValue = document.querySelector("#modelGameValue");
const modelGameDetail = document.querySelector("#modelGameDetail");
const lastUserAction = document.querySelector("#lastUserAction");
const lastModelAction = document.querySelector("#lastModelAction");

const state = {
  timer: null,
  recent: [],
  history: [],
  chartRange: "1h",
  chartPoints: [],
  chartOverlays: [],
  chartComparisons: [],
  chartSummary: null,
  chartWindowPercent: 100,
  chartAnimationFrame: null,
  chartCrosshair: null,
  coinSearchTimer: null,
  notifiedAlertIds: new Set(),
  alertNotificationsPrimed: false,
  profileId: window.localStorage.getItem("cryptoTrackerProfileId") || "1",
};

function formatUsd(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: value >= 100 ? 2 : 6,
  }).format(value);
}

function formatDateTime(value) {
  if (!value) {
    return "--";
  }
  return new Intl.DateTimeFormat("en-US", {
    hour: "numeric",
    minute: "2-digit",
    second: "2-digit",
  }).format(new Date(value));
}

function formatPercent(value) {
  if (value === null || value === undefined) {
    return "--";
  }
  const sign = value > 0 ? "+" : "";
  return `${sign}${Number(value).toFixed(2)}%`;
}

function formatCoinAmount(value) {
  return Number(value).toLocaleString("en-US", {
    maximumFractionDigits: 8,
  });
}

function emptyListItem(message) {
  const item = document.createElement("li");
  item.className = "empty-row";
  item.textContent = message;
  return item;
}

function setStatus(label, stateName) {
  statusBadge.textContent = label;
  statusBadge.dataset.state = stateName;
}

function selectedCoinLabel() {
  return coinSearch.value.trim() || selectedCoinId.value;
}

function selectedCoinValue() {
  return selectedCoinId.value;
}

function selectedProfileId() {
  return state.profileId || "1";
}

function updateExportLinks() {
  const coin = encodeURIComponent(selectedCoinValue());
  const profile = encodeURIComponent(selectedProfileId());
  exportPrices.href = `/api/export/prices?coin=${coin}`;
  exportGuesses.href = `/api/export/guesses?coin=${coin}&profile_id=${profile}`;
  exportPredictions.href = `/api/export/predictions?coin=${coin}`;
  exportGames.href = `/api/export/game_sessions?coin=${coin}&profile_id=${profile}`;
  exportReport.href = `/api/report?coin=${coin}&profile_id=${profile}`;
}

function renderProfiles(payload) {
  state.profileId = String(payload.active_profile_id || selectedProfileId());
  window.localStorage.setItem("cryptoTrackerProfileId", state.profileId);
  profileSelect.replaceChildren(
    ...payload.profiles.map((profile) => {
      const option = document.createElement("option");
      option.value = profile.id;
      option.textContent = profile.display_name;
      option.selected = String(profile.id) === state.profileId;
      return option;
    }),
  );
  profileState.textContent = `${payload.profiles.length} local`;
  updateExportLinks();
}

function renderPortfolio(payload) {
  const portfolio = payload.portfolio;
  portfolioState.textContent = `${portfolio.holding_count} holding${portfolio.holding_count === 1 ? "" : "s"}`;
  portfolioValue.textContent = formatUsd(portfolio.total_value_usd || 0);

  portfolioPnl.textContent = formatUsd(portfolio.total_profit_loss_usd || 0);
  if ((portfolio.total_profit_loss_usd || 0) !== 0) {
    portfolioPnl.dataset.direction = portfolio.total_profit_loss_usd > 0 ? "up" : "down";
  } else {
    delete portfolioPnl.dataset.direction;
  }
  portfolioPnlDetail.textContent =
    portfolio.total_profit_loss_percent === null ? "No cost basis yet" : formatPercent(portfolio.total_profit_loss_percent);

  const unpriced = portfolio.unpriced_holding_count;
  portfolioAllocation.textContent =
    portfolio.holding_count === 0
      ? "No holdings"
      : `${portfolio.priced_holding_count} priced${unpriced > 0 ? ` | ${unpriced} unpriced` : ""}`;

  renderPortfolioHoldings(portfolio.holdings);
  renderPortfolioTransactions(portfolio.transactions);
  syncSelectedHoldingInputs(portfolio.holdings);
}

function renderPortfolioHoldings(holdings) {
  if (holdings.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-row";
    empty.textContent = "No holdings saved";
    portfolioHoldings.replaceChildren(empty);
    return;
  }

  portfolioHoldings.replaceChildren(
    ...holdings.map((holding) => {
      const row = document.createElement("div");
      row.className = "portfolio-holding-row";

      const selectButton = document.createElement("button");
      selectButton.type = "button";
      selectButton.className = "portfolio-holding-select";
      selectButton.textContent = `${holding.name} (${holding.symbol || holding.coin})`;
      selectButton.addEventListener("click", () => {
        selectedCoinId.value = holding.coin;
        coinSearch.value = `${holding.name} (${holding.symbol || holding.coin})`;
        startPolling();
      });

      const amount = document.createElement("span");
      amount.textContent = `${formatCoinAmount(holding.quantity)} coins`;

      const value = document.createElement("strong");
      value.textContent = holding.value_usd === null ? "No price" : formatUsd(holding.value_usd);

      const detail = document.createElement("small");
      const allocation = holding.allocation_percent === null ? "--" : `${holding.allocation_percent.toFixed(1)}%`;
      const profitLoss = holding.profit_loss_usd === null ? "--" : formatUsd(holding.profit_loss_usd);
      detail.textContent = `${allocation} allocation | P/L ${profitLoss}`;
      if (holding.profit_loss_usd !== null && holding.profit_loss_usd !== 0) {
        detail.dataset.direction = holding.profit_loss_usd > 0 ? "up" : "down";
      }

      row.replaceChildren(selectButton, amount, value, detail);
      return row;
    }),
  );
}

function renderPortfolioTransactions(transactions) {
  portfolioTransactions.replaceChildren(
    ...(transactions.length === 0
      ? [emptyListItem("No portfolio activity")]
      : transactions.map((transaction) => {
      const item = document.createElement("li");
      const label = document.createElement("span");
      label.textContent = `${transaction.name} ${formatCoinAmount(transaction.quantity_after)} coins`;
      const value = document.createElement("strong");
      const sign = transaction.quantity_delta >= 0 ? "+" : "";
      value.textContent = `${sign}${formatCoinAmount(transaction.quantity_delta)}`;
      item.replaceChildren(label, value);
      return item;
    })),
  );
}

function syncSelectedHoldingInputs(holdings) {
  const selected = holdings.find((holding) => holding.coin === selectedCoinValue());
  if (document.activeElement !== holdingQuantity) {
    holdingQuantity.value = selected ? selected.quantity : "0";
  }
  if (document.activeElement !== holdingAverageCost) {
    holdingAverageCost.value = selected ? selected.average_cost_usd : "0";
  }
}

function renderBriefing(payload) {
  const sections = payload.sections || {};
  briefingState.textContent = payload.status === "ready" ? `${payload.range.toUpperCase()} brief` : "Waiting";
  briefingHeadline.textContent = payload.headline || "Waiting for local price data.";
  briefingPrice.textContent = sections.price || "--";
  briefingTrend.textContent = sections.trend || "--";
  briefingRisk.textContent = sections.risk || "--";
  briefingAlerts.textContent = sections.alerts || "--";
  briefingConfidence.textContent = sections.model_confidence || "--";
  if (payload.metrics && payload.metrics.risk_level) {
    briefingRisk.dataset.risk = payload.metrics.risk_level;
  } else {
    delete briefingRisk.dataset.risk;
  }
}

async function fetchBriefing() {
  briefingState.textContent = "Loading";
  try {
    const params = new URLSearchParams({
      coin: selectedCoinValue(),
      range: state.chartRange,
    });
    const response = await fetch(`/api/briefing?${params.toString()}`);
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Briefing unavailable.");
    }
    renderBriefing(data);
  } catch (error) {
    briefingState.textContent = "Unavailable";
    briefingHeadline.textContent = error.message;
  }
}

async function fetchPortfolio() {
  portfolioState.textContent = "Loading";
  try {
    const response = await fetch(`/api/portfolio?profile_id=${encodeURIComponent(selectedProfileId())}`);
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Portfolio unavailable.");
    }
    renderPortfolio(data);
  } catch (error) {
    portfolioState.textContent = error.message;
  }
}

async function savePortfolioHolding() {
  portfolioState.textContent = "Saving";
  try {
    const response = await fetch("/api/portfolio/holdings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        profile_id: selectedProfileId(),
        coin: selectedCoinValue(),
        quantity: Number.parseFloat(holdingQuantity.value || "0"),
        average_cost_usd: Number.parseFloat(holdingAverageCost.value || "0"),
      }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Holding save failed.");
    }
    renderPortfolio(data);
  } catch (error) {
    portfolioState.textContent = error.message;
  }
}

async function loadProfiles() {
  try {
    const response = await fetch(`/api/profiles?profile_id=${encodeURIComponent(selectedProfileId())}`);
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Profiles unavailable.");
    }
    renderProfiles(data);
  } catch (error) {
    profileState.textContent = error.message;
  }
}

async function createLocalProfile() {
  profileState.textContent = "Saving";
  try {
    const response = await fetch("/api/profiles", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ display_name: newProfileName.value }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Profile save failed.");
    }
    newProfileName.value = "";
    renderProfiles(data);
    startPolling();
  } catch (error) {
    profileState.textContent = error.message;
  }
}

function activateTab(tabName, focusButton = false) {
  tabButtons.forEach((button) => {
    const active = button.dataset.tab === tabName;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-selected", active ? "true" : "false");
    if (active && focusButton) {
      button.focus();
    }
  });

  tabPanels.forEach((panel) => {
    const active = panel.dataset.tabPanel === tabName;
    panel.classList.toggle("is-active", active);
    panel.hidden = !active;
  });

  if (tabName === "track") {
    renderChart();
  }
}

function moveTabFocus(currentButton, direction) {
  const index = tabButtons.indexOf(currentButton);
  if (index === -1) {
    return;
  }
  const nextIndex = (index + direction + tabButtons.length) % tabButtons.length;
  activateTab(tabButtons[nextIndex].dataset.tab, true);
}

function renderCoinResults(coins) {
  coinResults.replaceChildren(
    ...coins.map((coin) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "coin-result";
      button.textContent = `${coin.name} (${coin.symbol || coin.id})`;
      button.addEventListener("click", () => {
        selectedCoinId.value = coin.id;
        coinSearch.value = `${coin.name} (${coin.symbol || coin.id})`;
        coinResults.replaceChildren();
        startPolling();
      });
      return button;
    }),
  );
}

async function fetchCoinResults() {
  window.clearTimeout(state.coinSearchTimer);
  state.coinSearchTimer = window.setTimeout(async () => {
    try {
      const response = await fetch(`/api/coins?q=${encodeURIComponent(coinSearch.value)}&limit=8`);
      const data = await response.json();
      if (response.ok && data.ok) {
        renderCoinResults(data.coins);
      }
    } catch (error) {
      coinResults.replaceChildren();
    }
  }, 180);
}

async function loadStrategies() {
  try {
    const response = await fetch("/api/strategies");
    const data = await response.json();
    if (!response.ok || !data.ok) {
      return;
    }
    for (const select of [gameStrategy, backtestStrategy]) {
      const selected = select.value;
      select.replaceChildren(
        ...data.strategies.map((strategy) => {
          const option = document.createElement("option");
          option.value = strategy.id;
          option.textContent = strategy.name;
          option.selected = strategy.id === selected;
          return option;
        }),
      );
    }
  } catch (error) {
    return;
  }
}

function renderWatchlist(items) {
  watchlistState.textContent = `${items.length} saved`;
  portfolioWatchlist.textContent = `${items.length}`;

  if (items.length === 0) {
    const empty = document.createElement("div");
    empty.className = "watchlist-empty";
    empty.textContent = "No coins saved";
    watchlistRows.replaceChildren(empty);
    return;
  }

  watchlistRows.replaceChildren(
    ...items.map((item) => {
      const row = document.createElement("div");
      row.className = "watchlist-row";

      const selectButton = document.createElement("button");
      selectButton.type = "button";
      selectButton.className = "watchlist-select";
      selectButton.textContent = `${item.name} (${item.symbol || item.id})`;
      selectButton.addEventListener("click", () => {
        selectedCoinId.value = item.id;
        coinSearch.value = `${item.name} (${item.symbol || item.id})`;
        startPolling();
      });

      const price = document.createElement("strong");
      price.textContent = typeof item.price_usd === "number" ? formatUsd(item.price_usd) : "--";

      const change = document.createElement("span");
      if (typeof item.change_24h === "number") {
        const sign = item.change_24h >= 0 ? "+" : "";
        change.textContent = `${sign}${item.change_24h.toFixed(2)}%`;
        change.dataset.direction = item.change_24h >= 0 ? "up" : "down";
      } else {
        change.textContent = item.error || "--";
      }

      const prediction = document.createElement("span");
      prediction.textContent =
        item.prediction && item.prediction.status === "ready"
          ? `Model ${item.prediction.direction.toUpperCase()}`
          : item.ok
            ? "Model --"
            : "Stale";

      const stats = document.createElement("div");
      stats.className = "watchlist-stats";
      stats.replaceChildren(price, change, prediction);

      const removeButton = document.createElement("button");
      removeButton.type = "button";
      removeButton.className = "watchlist-remove secondary-button";
      removeButton.textContent = "Remove";
      removeButton.addEventListener("click", () => removeWatchlistCoin(item.id));

      row.replaceChildren(selectButton, stats, removeButton);
      return row;
    }),
  );
}

async function fetchWatchlistPrices() {
  try {
    const response = await fetch("/api/watchlist/prices");
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Watchlist unavailable.");
    }
    renderWatchlist(data.watchlist);
  } catch (error) {
    watchlistState.textContent = "Unavailable";
  }
}

async function addWatchlistCoin() {
  watchlistState.textContent = "Saving";
  try {
    const response = await fetch("/api/watchlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ coin: selectedCoinValue() }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Watchlist save failed.");
    }
    fetchWatchlistPrices();
  } catch (error) {
    watchlistState.textContent = error.message;
  }
}

async function removeWatchlistCoin(coinId) {
  watchlistState.textContent = "Removing";
  try {
    const response = await fetch(`/api/watchlist/${encodeURIComponent(coinId)}`, {
      method: "DELETE",
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Watchlist remove failed.");
    }
    fetchWatchlistPrices();
  } catch (error) {
    watchlistState.textContent = error.message;
  }
}

function renderAlertTypes(types) {
  if (!Array.isArray(types) || types.length === 0) {
    return;
  }
  const selected = alertType.value;
  alertType.replaceChildren(
    ...types.map((type) => {
      const option = document.createElement("option");
      option.value = type.id;
      option.textContent = type.name;
      option.dataset.thresholdRequired = type.threshold_required ? "true" : "false";
      option.selected = type.id === selected;
      return option;
    }),
  );
  updateAlertThresholdState();
}

function updateAlertThresholdState() {
  const selected = alertType.selectedOptions[0];
  const required = !selected || selected.dataset.thresholdRequired !== "false";
  alertThreshold.disabled = !required;
  alertThreshold.value = required ? alertThreshold.value || "1" : "";
}

function renderAlerts(payload) {
  renderAlertTypes(payload.types);
  alertState.textContent = `${payload.rules.length} rules | ${payload.events.length} active`;
  portfolioAlerts.textContent = `${payload.events.length}`;

  if (payload.rules.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-row";
    empty.textContent = "No alert rules";
    alertRules.replaceChildren(empty);
  } else {
    alertRules.replaceChildren(
      ...payload.rules.map((rule) => {
      const row = document.createElement("div");
      row.className = "alert-rule";

      const label = document.createElement("span");
      const threshold = rule.threshold === null || rule.threshold === undefined ? "" : ` ${rule.threshold}`;
      label.textContent = `${rule.type.replace("_", " ")}${threshold}`;

      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "alert-remove secondary-button";
      remove.textContent = "Remove";
      remove.addEventListener("click", () => deleteAlertRule(rule.id));

      row.replaceChildren(label, remove);
      return row;
      }),
    );
  }

  alertEvents.replaceChildren(
    ...(payload.events.length === 0
      ? [emptyListItem("No triggered alerts")]
      : payload.events.map((event) => {
      const item = document.createElement("li");
      const message = document.createElement("span");
      message.textContent = event.message;
      const price = document.createElement("strong");
      price.textContent = typeof event.price_usd === "number" ? formatUsd(event.price_usd) : "--";
      item.replaceChildren(message, price);
      return item;
    })),
  );

  notifyForNewAlerts(payload.events);
}

function notifyForNewAlerts(events) {
  if (!state.alertNotificationsPrimed) {
    events.forEach((event) => state.notifiedAlertIds.add(event.id));
    state.alertNotificationsPrimed = true;
    return;
  }

  events.forEach((event) => {
    if (state.notifiedAlertIds.has(event.id)) {
      return;
    }
    state.notifiedAlertIds.add(event.id);
    if ("Notification" in window && Notification.permission === "granted") {
      new Notification("Crypto alert", { body: event.message });
    }
  });
}

function requestNotificationPermission() {
  if ("Notification" in window && Notification.permission === "default") {
    Notification.requestPermission();
  }
}

async function fetchAlerts() {
  try {
    const response = await fetch(`/api/alerts?coin=${encodeURIComponent(selectedCoinValue())}`);
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Alerts unavailable.");
    }
    renderAlerts(data);
  } catch (error) {
    alertState.textContent = error.message;
  }
}

async function addAlertRule() {
  alertState.textContent = "Saving";
  try {
    const response = await fetch("/api/alerts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        coin: selectedCoinValue(),
        type: alertType.value,
        threshold: alertThreshold.disabled ? null : Number.parseFloat(alertThreshold.value || "0"),
      }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Alert save failed.");
    }
    requestNotificationPermission();
    renderAlerts(data);
  } catch (error) {
    alertState.textContent = error.message;
  }
}

async function deleteAlertRule(ruleId) {
  alertState.textContent = "Removing";
  try {
    const response = await fetch(`/api/alerts/${ruleId}?coin=${encodeURIComponent(selectedCoinValue())}`, {
      method: "DELETE",
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Alert remove failed.");
    }
    renderAlerts(data);
  } catch (error) {
    alertState.textContent = error.message;
  }
}

async function clearAlertEvents() {
  alertState.textContent = "Clearing";
  try {
    const response = await fetch("/api/alerts/events/clear", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ coin: selectedCoinValue() }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Alert clear failed.");
    }
    renderAlerts(data);
  } catch (error) {
    alertState.textContent = error.message;
  }
}

function renderRecentPrices() {
  const items = state.recent.map((entry) => {
      const item = document.createElement("li");
      item.innerHTML = `<span>${entry.time}</span><strong>${entry.price}</strong>`;
      return item;
  });
  if (items.length === 0) {
    const empty = document.createElement("li");
    empty.className = "empty-row";
    empty.textContent = "Waiting for live prices";
    items.push(empty);
  }
  recentPrices.replaceChildren(...items);
}

function resizeChart() {
  const rect = priceChart.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  priceChart.width = Math.max(320, Math.floor(rect.width * ratio));
  priceChart.height = Math.max(220, Math.floor(rect.height * ratio));
  chartContext.setTransform(ratio, 0, 0, ratio, 0, 0);
  return { width: rect.width, height: rect.height };
}

function visibleChartPoints(points = state.history) {
  if (points.length <= 2) {
    return points;
  }
  const visibleCount = Math.max(2, Math.ceil(points.length * (state.chartWindowPercent / 100)));
  return points.slice(-visibleCount);
}

function comparisonDrawSeries(baseFirstPrice) {
  return state.chartComparisons.map((comparison) => {
    const visible = visibleChartPoints(comparison.series || []);
    return {
      coin: comparison.coin,
      series: visible
        .filter((point) => point.change_percent !== null)
        .map((point) => ({
          ...point,
          mapped_price: baseFirstPrice * (1 + point.change_percent / 100),
        })),
    };
  });
}

function renderChart(animate = false) {
  if (state.chartAnimationFrame) {
    window.cancelAnimationFrame(state.chartAnimationFrame);
    state.chartAnimationFrame = null;
  }
  if (!animate) {
    drawChart(1);
    return;
  }
  const startedAt = performance.now();
  const step = (timestamp) => {
    const progress = Math.min((timestamp - startedAt) / 420, 1);
    drawChart(progress);
    if (progress < 1) {
      state.chartAnimationFrame = window.requestAnimationFrame(step);
    }
  };
  state.chartAnimationFrame = window.requestAnimationFrame(step);
}

function drawChart(progress) {
  const { width, height } = resizeChart();
  chartContext.clearRect(0, 0, width, height);
  state.chartPoints = [];

  const padding = { top: 18, right: 22, bottom: 32, left: 62 };
  const chartWidth = width - padding.left - padding.right;
  const chartHeight = height - padding.top - padding.bottom;
  const visible = visibleChartPoints();

  chartContext.strokeStyle = "#d9e0e7";
  chartContext.lineWidth = 1;
  chartContext.beginPath();
  for (let i = 0; i <= 3; i += 1) {
    const y = padding.top + (chartHeight / 3) * i;
    chartContext.moveTo(padding.left, y);
    chartContext.lineTo(width - padding.right, y);
  }
  chartContext.stroke();

  pointCount.textContent = `${visible.length}/${state.history.length} points`;

  if (visible.length < 2) {
    chartContext.fillStyle = "#5c6875";
    chartContext.font = "700 15px system-ui, sans-serif";
    chartContext.fillText("No chartable price history yet", padding.left, padding.top + 28);
    renderChartAnnotations([]);
    return;
  }

  const comparisonSeries = comparisonDrawSeries(visible[0].price_usd);
  const comparisonPrices = comparisonSeries.flatMap((comparison) => comparison.series.map((point) => point.mapped_price));
  const prices = visible.map((point) => point.price_usd).concat(comparisonPrices);
  const minPrice = Math.min(...prices);
  const maxPrice = Math.max(...prices);
  const range = maxPrice - minPrice || Math.max(maxPrice * 0.01, 1);

  function xFor(index, total) {
    if (total === 1) {
      return padding.left;
    }
    return padding.left + (chartWidth * index) / (total - 1);
  }

  function yFor(price) {
    return padding.top + chartHeight - ((price - minPrice) / range) * chartHeight;
  }

  drawLine(
    visible,
    (point) => point.price_usd,
    "#0969da",
    3,
    progress,
    xFor,
    yFor,
  );

  visible.forEach((point, index) => {
    const x = xFor(index, visible.length);
    const y = yFor(point.price_usd);
    state.chartPoints.push({ x, y, point });
  });

  comparisonSeries.forEach((comparison, index) => {
    drawLine(
      comparison.series,
      (point) => point.mapped_price,
      index === 0 ? "#7c3aed" : "#0f766e",
      2,
      progress,
      xFor,
      yFor,
    );
  });

  const visibleOverlays = drawOverlays(visible, xFor, yFor);
  drawCrosshair();

  const lastPoint = visible[visible.length - 1];
  chartContext.fillStyle = "#0969da";
  chartContext.beginPath();
  chartContext.arc(xFor(visible.length - 1, visible.length), yFor(lastPoint.price_usd), 4, 0, Math.PI * 2);
  chartContext.fill();

  chartContext.fillStyle = "#5c6875";
  chartContext.font = "700 12px system-ui, sans-serif";
  chartContext.fillText(formatUsd(maxPrice), 8, padding.top + 4);
  chartContext.fillText(formatUsd(minPrice), 8, height - padding.bottom + 4);
  chartContext.fillText(formatUsd(lastPoint.price_usd), width - padding.right - 92, yFor(lastPoint.price_usd) - 8);
  renderChartAnnotations(visibleOverlays);
}

function drawLine(points, valueFor, color, lineWidth, progress, xFor, yFor) {
  if (points.length < 2) {
    return;
  }
  const maxIndex = Math.max(1, Math.floor((points.length - 1) * progress));
  chartContext.strokeStyle = color;
  chartContext.lineWidth = lineWidth;
  chartContext.lineJoin = "round";
  chartContext.lineCap = "round";
  chartContext.beginPath();
  points.slice(0, maxIndex + 1).forEach((point, index) => {
    const x = xFor(index, points.length);
    const y = yFor(valueFor(point));
    if (index === 0) {
      chartContext.moveTo(x, y);
    } else {
      chartContext.lineTo(x, y);
    }
  });
  chartContext.stroke();
}

function drawOverlays(visible, xFor, yFor) {
  const overlays = [];
  state.chartOverlays.forEach((overlay) => {
    const index = nearestPointIndex(visible, overlay.timestamp);
    if (index < 0) {
      return;
    }
    const point = visible[index];
    const x = xFor(index, visible.length);
    const y = yFor(overlay.price_usd || point.price_usd);
    chartContext.fillStyle = overlay.type === "alert" ? "#9a6700" : "#2f3a45";
    chartContext.beginPath();
    chartContext.arc(x, y, 5, 0, Math.PI * 2);
    chartContext.fill();
    overlays.push({ ...overlay, price_usd: overlay.price_usd || point.price_usd });
  });
  return overlays;
}

function nearestPointIndex(points, timestamp) {
  const target = Date.parse(timestamp);
  if (!Number.isFinite(target)) {
    return -1;
  }
  let closestIndex = -1;
  let closestDistance = Number.POSITIVE_INFINITY;
  points.forEach((point, index) => {
    const pointTime = Date.parse(point.fetched_at);
    const distance = Math.abs(pointTime - target);
    if (distance < closestDistance) {
      closestDistance = distance;
      closestIndex = index;
    }
  });
  return closestIndex;
}

function drawCrosshair() {
  if (!state.chartCrosshair) {
    return;
  }
  chartContext.strokeStyle = "rgba(47, 58, 69, 0.45)";
  chartContext.lineWidth = 1;
  chartContext.setLineDash([5, 5]);
  chartContext.beginPath();
  chartContext.moveTo(state.chartCrosshair.x, 18);
  chartContext.lineTo(state.chartCrosshair.x, priceChart.getBoundingClientRect().height - 32);
  chartContext.moveTo(62, state.chartCrosshair.y);
  chartContext.lineTo(priceChart.getBoundingClientRect().width - 22, state.chartCrosshair.y);
  chartContext.stroke();
  chartContext.setLineDash([]);
}

function renderChartAnnotations(overlays) {
  chartAnnotations.replaceChildren(
    ...(overlays.length === 0
      ? [emptyListItem("No visible chart annotations")]
      : overlays.slice(0, 6).map((overlay) => {
      const item = document.createElement("li");
      const label = document.createElement("span");
      label.textContent = `${overlay.label} ${formatDateTime(overlay.timestamp)}`;
      const value = document.createElement("strong");
      value.textContent = overlay.price_usd === null ? "--" : formatUsd(overlay.price_usd);
      item.replaceChildren(label, value);
      return item;
    })),
  );
}

async function fetchHistory() {
  chartStatus.textContent = "Loading";
  try {
    const comparison = chartComparison.value && chartComparison.value !== selectedCoinValue() ? chartComparison.value : "";
    const params = new URLSearchParams({
      coin: selectedCoinValue(),
      range: state.chartRange,
      compare: comparison,
    });
    const response = await fetch(`/api/chart?${params.toString()}`);
    const data = await response.json();
    if (response.ok && data.ok) {
      state.history = data.series || data.prices || [];
      state.chartOverlays = data.overlays || [];
      state.chartComparisons = data.comparisons || [];
      state.chartSummary = data.summary || null;
      renderChart(true);
      chartStatus.textContent = data.stale && data.error ? `Stale: ${data.error}` : state.chartRange.toUpperCase();
      chartSummary.textContent =
        data.summary && data.summary.price_change_percent !== null
          ? [
            `${formatUsd(data.summary.min_price_usd)} - ${formatUsd(data.summary.max_price_usd)}`,
            formatPercent(data.summary.price_change_percent),
          ].join(" | ")
          : "No range summary";
      fetchPrediction();
    } else {
      throw new Error(data.error || "Chart request failed.");
    }
  } catch (error) {
    state.history = [];
    state.chartOverlays = [];
    state.chartComparisons = [];
    state.chartSummary = null;
    renderChart();
    chartStatus.textContent = error.message;
    chartSummary.textContent = "--";
  }
}

function setChartRange(rangeName) {
  state.chartRange = rangeName;
  rangeButtons.forEach((button) => {
    button.classList.toggle("is-active", button.dataset.range === rangeName);
  });
  fetchHistory();
}

function setChartWindowPercent(value) {
  const percent = Math.min(Math.max(Number.parseInt(value, 10) || 100, 20), 100);
  state.chartWindowPercent = percent;
  chartScrubber.value = percent;
  renderChart();
}

function zoomChart(delta) {
  setChartWindowPercent(state.chartWindowPercent + delta);
}

function showChartTooltip(event) {
  if (state.chartPoints.length === 0) {
    chartTooltip.hidden = true;
    return;
  }
  const rect = priceChart.getBoundingClientRect();
  const x = event.clientX - rect.left;
  let closest = state.chartPoints[0];
  for (const chartPoint of state.chartPoints) {
    if (Math.abs(chartPoint.x - x) < Math.abs(closest.x - x)) {
      closest = chartPoint;
    }
  }

  state.chartCrosshair = closest;
  renderChart();
  chartTooltip.hidden = false;
  chartTooltip.style.left = `${Math.min(Math.max(closest.x + 12, 8), rect.width - 160)}px`;
  chartTooltip.style.top = `${Math.max(closest.y - 38, 8)}px`;
  const tooltipPrice = `<strong>${formatUsd(closest.point.price_usd)}</strong>`;
  const tooltipTime = `<span>${formatDateTime(closest.point.fetched_at)}</span>`;
  const tooltipRange = `<span>${state.chartRange.toUpperCase()}</span>`;
  chartTooltip.innerHTML = `${tooltipPrice}${tooltipTime}${tooltipRange}`;
}

function hideChartTooltip() {
  state.chartCrosshair = null;
  renderChart();
  chartTooltip.hidden = true;
}

function renderPrediction(data) {
  const lstm = data.lstm;
  const classifier = data.classifier;

  if (lstm.status === "ready") {
    lstmPrediction.textContent = formatUsd(lstm.predicted_price_usd);
    const sign = lstm.predicted_change_percent >= 0 ? "+" : "";
    lstmDetail.textContent = `${sign}${lstm.predicted_change_percent.toFixed(3)}% next step`;
  } else {
    lstmPrediction.textContent = "--";
    lstmDetail.textContent = lstm.message;
  }

  if (classifier.status === "ready") {
    classifierPrediction.textContent = classifier.direction.toUpperCase();
    classifierPrediction.dataset.direction = classifier.direction;
    classifierDetail.textContent = `${Math.round(classifier.confidence * 100)}% confidence`;
  } else {
    classifierPrediction.textContent = "--";
    delete classifierPrediction.dataset.direction;
    classifierDetail.textContent = classifier.message;
  }

  predictionState.textContent = lstm.status === "ready" || classifier.status === "ready" ? "Ready" : "Collecting";
}

function renderModelMetrics(payload) {
  const metrics = payload.metrics;
  const classifier = metrics.models.momentum_classifier;
  const lstm = metrics.models.trained_lstm || metrics.models.basic_lstm;

  if (classifier && classifier.resolved > 0 && classifier.accuracy !== null) {
    classifierMetric.textContent = `${Math.round(classifier.accuracy * 100)}%`;
    classifierMetricDetail.textContent = `${classifier.correct}/${classifier.resolved} resolved`;
  } else {
    classifierMetric.textContent = "--";
    classifierMetricDetail.textContent = "waiting for resolved predictions";
  }

  if (lstm && lstm.mean_absolute_error !== null) {
    lstmMetric.textContent = formatUsd(lstm.mean_absolute_error);
    lstmMetricDetail.textContent = `${lstm.resolved} resolved predictions`;
  } else {
    lstmMetric.textContent = "--";
    lstmMetricDetail.textContent = "waiting for resolved predictions";
  }

  if (classifier && classifier.average_confidence !== null) {
    confidenceMetric.textContent = `${Math.round(classifier.average_confidence * 100)}%`;
  } else {
    confidenceMetric.textContent = "--";
  }

  predictionLog.replaceChildren(
    ...(metrics.recent.length === 0
      ? [emptyListItem("Waiting for resolved predictions")]
      : metrics.recent.slice(0, 6).map((record) => {
      const item = document.createElement("li");
      const outcome = record.correct === null ? "pending" : record.correct ? "correct" : "missed";
      const label = record.model === "basic_lstm" ? "LSTM" : "Classifier";
      item.innerHTML = `<span>${label}</span><strong>${outcome}</strong>`;
      return item;
    })),
  );
  modelMetricsState.textContent = payload.range.toUpperCase();
}

async function fetchModelMetrics() {
  modelMetricsState.textContent = "Loading";
  try {
    const response = await fetch(`/api/model-metrics?coin=${encodeURIComponent(selectedCoinValue())}&range=${encodeURIComponent(state.chartRange)}`);
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Metrics request failed.");
    }
    renderModelMetrics(data);
  } catch (error) {
    modelMetricsState.textContent = error.message;
  }
}

function formatAccuracy(summary) {
  if (!summary || summary.resolved === 0) {
    return "--";
  }
  return `${Math.round(summary.accuracy * 100)}% (${summary.correct}/${summary.resolved})`;
}

function renderAccuracy(payload) {
  const accuracy = payload.accuracy;
  userAccuracy.textContent = formatAccuracy(accuracy.user);
  modelAccuracy.textContent = formatAccuracy(accuracy.classifier);

  accuracyLog.replaceChildren(
    ...(accuracy.recent.length === 0
      ? [emptyListItem("No guesses yet")]
      : accuracy.recent.map((record) => {
      const item = document.createElement("li");
      const outcome = record.correct === null ? "pending" : record.correct ? "correct" : "missed";
      item.innerHTML = `<span>${record.source} ${record.direction}</span><strong>${outcome}</strong>`;
      return item;
    })),
  );
}

function renderGame(payload) {
  const game = payload.game;
  if (!game || !game.active) {
    gameState.textContent = "Stopped";
    userGameValue.textContent = "--";
    userGameDetail.textContent = "--";
    modelGameValue.textContent = "--";
    modelGameDetail.textContent = "--";
    lastUserAction.textContent = "User: --";
    lastModelAction.textContent = "Model: --";
    return;
  }

  gameState.textContent = "Running";
  userGameValue.textContent = formatUsd(game.user.value);
  userGameDetail.textContent = `${formatUsd(game.user.cash)} cash | ${game.user.coins} coins | P/L ${formatUsd(game.user.profit_loss)}`;
  modelGameValue.textContent = formatUsd(game.model.value);
  modelGameDetail.textContent = `${formatUsd(game.model.cash)} cash | ${game.model.coins} coins | P/L ${formatUsd(game.model.profit_loss)}`;
  lastUserAction.textContent = `User: ${game.last_user_action}`;
  lastModelAction.textContent = `Model: ${game.last_model_action}`;
}

async function fetchAccuracy() {
  try {
    const response = await fetch(`/api/accuracy?coin=${encodeURIComponent(selectedCoinValue())}&profile_id=${encodeURIComponent(selectedProfileId())}`);
    const data = await response.json();
    if (response.ok && data.ok) {
      renderAccuracy(data);
    }
  } catch (error) {
    guessState.textContent = "Unavailable";
  }
}

async function fetchGame() {
  try {
    const response = await fetch(`/api/game?coin=${encodeURIComponent(selectedCoinValue())}`);
    const data = await response.json();
    if (response.ok && data.ok) {
      renderGame(data);
    }
  } catch (error) {
    gameState.textContent = "Unavailable";
  }
}

async function fetchPrediction() {
  try {
    const response = await fetch(`/api/prediction?coin=${encodeURIComponent(selectedCoinValue())}&profile_id=${encodeURIComponent(selectedProfileId())}`);
    const data = await response.json();
    if (response.ok && data.ok) {
      renderPrediction(data);
      fetchBriefing();
      fetchAccuracy();
      fetchModelMetrics();
    }
  } catch (error) {
    predictionState.textContent = "Unavailable";
  }
}

async function trainLstmModel() {
  trainingStatus.textContent = "Training";
  try {
    const response = await fetch("/api/lstm/train", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        coin: selectedCoinValue(),
        epochs: Number.parseInt(trainingEpochs.value || "25", 10),
        lookback: 7,
      }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Training failed.");
    }
    trainingStatus.textContent = `Trained on ${data.training_points} points`;
    fetchPrediction();
  } catch (error) {
    trainingStatus.textContent = error.message;
  }
}

function renderBacktest(payload) {
  const backtest = payload.backtest;
  backtestWinRate.textContent = backtest.win_rate === null ? "--" : `${Math.round(backtest.win_rate * 100)}%`;
  backtestWinDetail.textContent = `${backtest.correct_predictions}/${backtest.evaluated_predictions} predictions`;
  backtestProfit.textContent = formatUsd(backtest.profit_loss);
  backtestTradeDetail.textContent = `${backtest.trades} trades | final ${formatUsd(backtest.final_value)}`;
  backtestDrawdown.textContent = `${Math.round(backtest.max_drawdown * 100)}%`;
  backtestLog.replaceChildren(
    ...(backtest.recent_trades.length === 0
      ? [emptyListItem("No trades in this replay")]
      : backtest.recent_trades.map((trade) => {
      const item = document.createElement("li");
      const outcome = trade.correct ? "correct" : "missed";
      item.innerHTML = `<span>${trade.action} on ${trade.direction}</span><strong>${outcome}</strong>`;
      return item;
    })),
  );
  backtestState.textContent = payload.range.toUpperCase();
}

async function runBacktestSimulation() {
  backtestState.textContent = "Running";
  try {
    const response = await fetch("/api/backtest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        coin: selectedCoinValue(),
        range: state.chartRange,
        strategy: backtestStrategy.value,
        starting_cash: Number.parseFloat(backtestCash.value || "0"),
        starting_coins: Number.parseFloat(backtestCoins.value || "0"),
        lookback: 5,
      }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Backtest failed.");
    }
    renderBacktest(data);
  } catch (error) {
    backtestState.textContent = error.message;
  }
}

async function submitGuess(direction) {
  guessState.textContent = "Saving";
  try {
    const response = await fetch("/api/guess", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ coin: selectedCoinValue(), direction, profile_id: selectedProfileId() }),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Guess failed.");
    }
    renderAccuracy(data);
    guessState.textContent = "Saved";
  } catch (error) {
    guessState.textContent = error.message;
  }
}

function renderPrice(data) {
  selectedCoin.textContent = selectedCoinLabel();
  currentPrice.textContent = formatUsd(data.price_usd);

  if (typeof data.change_24h === "number") {
    const sign = data.change_24h >= 0 ? "+" : "";
    dailyChange.textContent = `${sign}${data.change_24h.toFixed(2)}%`;
    dailyChange.dataset.direction = data.change_24h >= 0 ? "up" : "down";
  } else {
    dailyChange.textContent = "--";
    delete dailyChange.dataset.direction;
  }

  updatedAt.textContent = formatDateTime(data.last_updated_at || data.fetched_at);
  state.recent.unshift({
    time: formatDateTime(data.fetched_at),
    price: formatUsd(data.price_usd),
  });
  state.recent = state.recent.slice(0, 6);
  renderRecentPrices();
  fetchHistory();
}

async function fetchPrice() {
  const coin = selectedCoinValue();
  setStatus("Refreshing", "loading");

  try {
    const response = await fetch(`/api/price?coin=${encodeURIComponent(coin)}`);
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Price request failed.");
    }

    renderPrice(data);
    fetchGame();
    if (data.stale) {
      setStatus(`Stale: ${data.source_error || "using cached price"}`, "error");
    } else if (data.throttled || data.cache_hit) {
      setStatus("Cached", "ok");
    } else {
      setStatus("Live", "ok");
    }
  } catch (error) {
    setStatus(error.message, "error");
  } finally {
    fetchWatchlistPrices();
    fetchAlerts();
    fetchPortfolio();
  }
}

async function postGameAction(path, payload = {}) {
  gameState.textContent = "Updating";
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok || !data.ok) {
    throw new Error(data.error || "Game action failed.");
  }
  renderGame(data);
}

async function startTradingGame() {
  try {
    await postGameAction("/api/game/start", {
      coin: selectedCoinValue(),
      profile_id: selectedProfileId(),
      strategy: gameStrategy.value,
      starting_cash: Number.parseFloat(startingCash.value || "0"),
      starting_coins: Number.parseFloat(startingCoins.value || "0"),
    });
  } catch (error) {
    gameState.textContent = error.message;
  }
}

async function stopTradingGame() {
  try {
    await postGameAction("/api/game/stop");
  } catch (error) {
    gameState.textContent = error.message;
  }
}

async function buyGameCoins() {
  try {
    await postGameAction("/api/game/buy", {
      coin: selectedCoinValue(),
      amount_usd: Number.parseFloat(buyAmount.value || "0"),
    });
  } catch (error) {
    gameState.textContent = error.message;
  }
}

async function sellGameCoins() {
  try {
    await postGameAction("/api/game/sell", {
      coin: selectedCoinValue(),
      coin_amount: Number.parseFloat(sellAmount.value || "0"),
    });
  } catch (error) {
    gameState.textContent = error.message;
  }
}

function normalizedIntervalMs() {
  const seconds = Number.parseInt(refreshInterval.value, 10);
  const safeSeconds = Number.isFinite(seconds) ? Math.min(Math.max(seconds, 5), 300) : 15;
  refreshInterval.value = safeSeconds;
  return safeSeconds * 1000;
}

function startPolling() {
  window.clearInterval(state.timer);
  updateExportLinks();
  state.recent = [];
  state.history = [];
  state.chartOverlays = [];
  state.chartComparisons = [];
  state.chartSummary = null;
  state.chartCrosshair = null;
  state.notifiedAlertIds = new Set();
  state.alertNotificationsPrimed = false;
  renderRecentPrices();
  renderChart();
  hideChartTooltip();
  renderPrediction({
    lstm: { status: "waiting", message: "Collecting price points" },
    classifier: { status: "waiting", message: "Collecting price points" },
  });
  renderBriefing({
    status: "waiting",
    headline: "Waiting for local price data.",
    sections: {},
    metrics: {},
  });
  fetchModelMetrics();
  fetchAccuracy();
  fetchGame();
  fetchPortfolio();
  fetchPrice();
  state.timer = window.setInterval(fetchPrice, normalizedIntervalMs());
}

coinSearch.addEventListener("input", fetchCoinResults);
coinSearch.addEventListener("focus", fetchCoinResults);
refreshInterval.addEventListener("change", startPolling);
refreshNow.addEventListener("click", fetchPrice);
profileSelect.addEventListener("change", () => {
  state.profileId = profileSelect.value;
  window.localStorage.setItem("cryptoTrackerProfileId", state.profileId);
  profileState.textContent = "Selected";
  startPolling();
});
createProfile.addEventListener("click", createLocalProfile);
tabButtons.forEach((button) => {
  button.addEventListener("click", () => activateTab(button.dataset.tab));
  button.addEventListener("keydown", (event) => {
    if (event.key === "ArrowRight") {
      event.preventDefault();
      moveTabFocus(button, 1);
    }
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      moveTabFocus(button, -1);
    }
  });
});
addCurrentCoin.addEventListener("click", addWatchlistCoin);
alertType.addEventListener("change", updateAlertThresholdState);
addAlert.addEventListener("click", addAlertRule);
clearAlerts.addEventListener("click", clearAlertEvents);
saveHolding.addEventListener("click", savePortfolioHolding);
trainLstm.addEventListener("click", trainLstmModel);
runBacktest.addEventListener("click", runBacktestSimulation);
guessUp.addEventListener("click", () => submitGuess("up"));
guessDown.addEventListener("click", () => submitGuess("down"));
rangeButtons.forEach((button) => {
  button.addEventListener("click", () => setChartRange(button.dataset.range));
});
chartComparison.addEventListener("change", fetchHistory);
chartZoomOut.addEventListener("click", () => zoomChart(15));
chartZoomIn.addEventListener("click", () => zoomChart(-15));
chartResetZoom.addEventListener("click", () => setChartWindowPercent(100));
chartScrubber.addEventListener("input", () => setChartWindowPercent(chartScrubber.value));
startGame.addEventListener("click", startTradingGame);
stopGame.addEventListener("click", stopTradingGame);
buyButton.addEventListener("click", buyGameCoins);
sellButton.addEventListener("click", sellGameCoins);
window.addEventListener("resize", renderChart);
priceChart.addEventListener("mousemove", showChartTooltip);
priceChart.addEventListener("mouseleave", hideChartTooltip);

loadStrategies();
loadProfiles();
startPolling();
