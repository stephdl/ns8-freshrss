<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("settings.title") }}</h2>
        <div class="title-description">
          {{ $t("settings.description") }}
        </div>
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getConfiguration">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-configuration')"
          :description="error.getConfiguration"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getStatus">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-status')"
          :description="error.getStatus"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row v-if="isRouteMissing">
      <cv-column>
        <NsInlineNotification
          kind="warning"
          :title="$t('settings.no_route_title')"
          :description="$t('settings.no_route_description')"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <!-- novalidate: the browser check would stop Save before the bar shows the refused fields -->
        <cv-form
          novalidate
          @submit.prevent="configureModule"
          @mousedown.capture="markPointerPress"
          @focusin="keepFocusClear"
          :class="[
            'settings-form',
            { 'save-failed': error.configureModule || isSaveRefused },
          ]"
        >
          <cv-tile light class="settings-section">
            <div class="section-intro">
              <h3>{{ $t("settings.web_access") }}</h3>
              <p>{{ $t("settings.web_access_description") }}</p>
            </div>
            <div class="section-body">
              <NsTextInput
                :label="$t('settings.host')"
                placeholder="rss.example.org"
                v-model.trim="host"
                class="mg-bottom maxwidth"
                :invalid-message="$t(error.host)"
                :disabled="stillLoading"
                ref="host"
              />
              <NsToggle
                value="letsEncrypt"
                :label="core.$t('apps_lets_encrypt.request_https_certificate')"
                v-model="isLetsEncryptEnabled"
                :disabled="stillLoading"
                class="mg-bottom"
                ref="lets_encrypt"
              >
                <template #tooltip>
                  <div class="mg-bottom-sm">
                    {{ core.$t("apps_lets_encrypt.lets_encrypt_tips") }}
                  </div>
                  <div class="mg-bottom-sm">
                    <cv-link @click="goToCertificates">
                      {{ core.$t("apps_lets_encrypt.go_to_tls_certificates") }}
                    </cv-link>
                  </div>
                </template>
                <template slot="text-left">{{
                  $t("settings.disabled")
                }}</template>
                <template slot="text-right">{{
                  $t("settings.enabled")
                }}</template>
              </NsToggle>
              <NsInlineNotification
                v-if="isLetsEncryptCurrentlyEnabled && !isLetsEncryptEnabled"
                kind="warning"
                :title="
                  core.$t('apps_lets_encrypt.lets_encrypt_disabled_warning')
                "
                :description="
                  core.$t(
                    'apps_lets_encrypt.lets_encrypt_disabled_warning_description',
                    {
                      node: status.node_ui_name
                        ? status.node_ui_name
                        : status.node,
                    }
                  )
                "
                :showCloseButton="false"
                class="maxwidth"
              />
              <NsInlineNotification
                v-if="validationErrorDetails.length"
                kind="error"
                :title="core.$t('apps_lets_encrypt.cannot_obtain_certificate')"
                :showCloseButton="false"
                class="maxwidth"
                ref="certificateError"
              >
                <template #description>
                  <div class="flex flex-col gap-2">
                    <div
                      v-for="(detail, index) in validationErrorDetails"
                      :key="index"
                    >
                      {{ detail }}
                    </div>
                  </div>
                </template>
              </NsInlineNotification>
            </div>
          </cv-tile>
          <cv-tile light class="settings-section">
            <div class="section-intro">
              <h3>{{ $t("settings.authentication") }}</h3>
              <p>{{ $t("settings.authentication_description") }}</p>
            </div>
            <div class="section-body">
              <NsInlineNotification
                v-if="isConfigLoaded && !userDomainOptions.length"
                kind="warning"
                :title="$t('settings.no_user_domain_title')"
                :description="$t('settings.no_user_domain_description')"
                :actionLabel="$t('settings.go_to_domains')"
                @action="goToDomains"
                :showCloseButton="false"
                class="maxwidth"
              />
              <template v-else>
                <NsComboBox
                  :key="userDomainComboKey"
                  v-model="userDomain"
                  :title="$t('settings.user_domain')"
                  :label="$t('settings.choose_user_domain')"
                  :options="userDomainOptions"
                  :autoFilter="true"
                  :autoHighlight="true"
                  :invalid-message="$t(error.user_domain)"
                  :disabled="stillLoading"
                  class="mg-bottom maxwidth"
                  ref="user_domain"
                />
                <NsInlineNotification
                  v-if="isConfigLoaded && isUserDomainMissing"
                  kind="warning"
                  :title="$t('settings.user_domain_missing_title')"
                  :description="$t('settings.user_domain_missing_description')"
                  :showCloseButton="false"
                  class="maxwidth"
                />
                <NsComboBox
                  :key="accessGroupComboKey"
                  v-model="accessGroup"
                  :title="$t('settings.access_group')"
                  :label="
                    loading.listDomainGroups
                      ? $t('common.loading')
                      : $t('settings.choose_access_group')
                  "
                  :options="accessGroupOptions"
                  :autoFilter="true"
                  :autoHighlight="true"
                  :invalid-message="$t(error.access_group)"
                  :helper-text="accessGroupHelper"
                  :disabled="
                    stillLoading || loading.listDomainGroups || !userDomain
                  "
                  class="mg-bottom maxwidth"
                  ref="access_group"
                />
                <NsInlineNotification
                  v-if="error.listDomainGroups"
                  kind="error"
                  :title="$t('action.list-domain-groups')"
                  :description="error.listDomainGroups"
                  :showCloseButton="false"
                  class="maxwidth"
                />
                <NsComboBox
                  :key="adminGroupComboKey"
                  v-model="adminGroup"
                  :title="$t('settings.admin_group')"
                  :label="
                    loading.listDomainGroups
                      ? $t('common.loading')
                      : $t('settings.choose_admin_group')
                  "
                  :options="adminGroupOptions"
                  :autoFilter="true"
                  :autoHighlight="true"
                  :invalid-message="$t(error.admin_group)"
                  :helper-text="adminGroupHelper"
                  :disabled="
                    stillLoading || loading.listDomainGroups || !userDomain
                  "
                  class="mg-bottom maxwidth"
                  ref="admin_group"
                />
                <NsInlineNotification
                  v-if="!loading.listDomainGroups && userDomain && !adminGroup"
                  kind="info"
                  :title="$t('settings.no_admin_title')"
                  :description="$t('settings.no_admin_description')"
                  :showCloseButton="false"
                  class="maxwidth"
                />
              </template>
            </div>
          </cv-tile>
          <cv-tile light class="settings-section">
            <div class="section-intro">
              <h3>{{ $t("settings.feeds") }}</h3>
              <p>{{ $t("settings.feeds_description") }}</p>
            </div>
            <div class="section-body">
              <NsComboBox
                v-model="refreshMinutes"
                :title="$t('settings.refresh_minutes')"
                :label="$t('settings.choose_refresh_minutes')"
                :options="refreshOptions"
                :invalid-message="$t(error.refresh_minutes)"
                :disabled="stillLoading"
                class="mg-bottom maxwidth"
                ref="refresh_minutes"
              />
              <div class="mg-bottom maxwidth">
                <NsToggle
                  value="api_enabled"
                  :label="$t('settings.api_enabled')"
                  v-model="isApiEnabled"
                  :disabled="stillLoading"
                  :formItem="false"
                >
                  <template slot="text-left">{{
                    $t("settings.disabled")
                  }}</template>
                  <template slot="text-right">{{
                    $t("settings.enabled")
                  }}</template>
                </NsToggle>
                <div class="bx--form__helper-text">
                  {{ $t("settings.api_enabled_tooltip") }}
                </div>
              </div>
              <NsInlineNotification
                v-if="isApiEnabled"
                kind="info"
                :title="$t('settings.api_password_title')"
                :description="$t('settings.api_password_description')"
                :showCloseButton="false"
                class="maxwidth"
              />
            </div>
          </cv-tile>
          <cv-tile light class="settings-section">
            <div class="section-intro">
              <h3>{{ $t("settings.email") }}</h3>
              <p>{{ $t("settings.email_description") }}</p>
            </div>
            <div class="section-body">
              <NsInlineNotification
                v-if="isConfigLoaded && !isSmarthostEnabled"
                kind="info"
                :title="$t('settings.no_smarthost_title')"
                :description="$t('settings.no_smarthost_description')"
                :actionLabel="$t('settings.go_to_smarthost')"
                @action="goToSmarthost"
                :showCloseButton="false"
                class="maxwidth"
              />
              <p v-else-if="isConfigLoaded" class="maxwidth">
                {{
                  $t("settings.smarthost_description", {
                    sender: senderAddress,
                  })
                }}
              </p>
            </div>
          </cv-tile>
          <!-- Sticky stops at its parent: keep the bar a child of the form -->
          <div ref="saveBar" class="save-bar">
            <NsInlineNotification
              v-if="isSaveRefused"
              kind="error"
              :title="$t('error.validation_error')"
              :description="refusedFields.join(', ')"
              :showCloseButton="false"
              class="save-error"
            />
            <NsInlineNotification
              v-if="error.configureModule"
              kind="error"
              :title="$t('action.configure-module')"
              :description="error.configureModule"
              :showCloseButton="false"
              class="save-error"
            />
            <NsButton
              kind="primary"
              :icon="Save20"
              :loading="loading.configureModule"
              :disabled="stillLoading || !isConfigLoaded"
              >{{ $t("settings.save") }}</NsButton
            >
          </div>
        </cv-form>
      </cv-column>
    </cv-row>
  </cv-grid>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import {
  QueryParamService,
  UtilService,
  TaskService,
  IconService,
  PageTitleService,
} from "@nethserver/ns8-ui-lib";

// The fields that can be refused, in the order of the page, with their label
const FIELD_LABELS = {
  host: "settings.host",
  lets_encrypt: "apps_lets_encrypt.request_https_certificate",
  user_domain: "settings.user_domain",
  access_group: "settings.access_group",
  admin_group: "settings.admin_group",
  refresh_minutes: "settings.refresh_minutes",
  api_enabled: "settings.api_enabled",
};

export default {
  name: "Settings",
  mixins: [
    TaskService,
    IconService,
    UtilService,
    QueryParamService,
    PageTitleService,
  ],
  pageTitle() {
    return this.$t("settings.title") + " - " + this.appName;
  },
  data() {
    return {
      q: {
        page: "settings",
      },
      status: {},
      validationErrorDetails: [],
      urlCheckInterval: null,
      isConfigLoaded: false,
      isSaveRefused: false,
      refusedFields: [],
      pointerPress: false,
      host: "",
      configuredHost: "",
      isLetsEncryptEnabled: false,
      isLetsEncryptCurrentlyEnabled: false,
      hasRoute: true,
      userDomain: "",
      configuredUserDomain: "",
      userDomains: [],
      accessGroup: "",
      domainGroups: [],
      userDomainComboKey: 0,
      accessGroupComboKey: 0,
      adminGroup: "",
      adminGroupComboKey: 0,
      // empty until the configuration loads, or the combo box shows the raw value
      refreshMinutes: "",
      isApiEnabled: true,
      isSmarthostEnabled: true,
      loading: {
        getConfiguration: false,
        configureModule: false,
        getStatus: false,
        listDomainGroups: false,
      },
      error: {
        getConfiguration: "",
        configureModule: "",
        getStatus: "",
        listDomainGroups: "",
        host: "",
        lets_encrypt: "",
        user_domain: "",
        access_group: "",
        admin_group: "",
        api_enabled: "",
        refresh_minutes: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    accessGroupHelper() {
      // "every user can sign in" would contradict an empty, failed group list
      if (!this.userDomain || this.error.listDomainGroups) {
        return "";
      }
      return this.accessGroup
        ? this.$t("settings.access_group_helper")
        : this.$t("settings.access_group_helper_none");
    },
    stillLoading() {
      return this.loading.getConfiguration || this.loading.configureModule;
    },
    isRouteMissing() {
      // a first configuration has no route yet: a saved host without route means a clone of an older release
      return (
        !this.loading.getConfiguration && this.configuredHost && !this.hasRoute
      );
    },
    adminGroupHelper() {
      if (!this.userDomain || this.error.listDomainGroups || !this.adminGroup) {
        return "";
      }
      return this.$t("settings.admin_group_helper");
    },
    senderAddress() {
      return "noreply@" + (this.configuredHost || "rss.example.org");
    },
    refreshOptions() {
      return [15, 30, 60].map((minutes) => ({
        name: String(minutes),
        label: this.$tc("settings.every_minutes", minutes, { minutes }),
        value: String(minutes),
      }));
    },
    userDomainOptions() {
      // keep the saved domain selectable while it is not in the cluster
      const domains = new Set(this.userDomains);
      if (this.configuredUserDomain) {
        domains.add(this.configuredUserDomain);
      }
      return [...domains].sort().map((domain) => ({
        name: domain,
        label: domain,
        value: domain,
      }));
    },
    isUserDomainMissing() {
      return !!this.userDomain && !this.userDomains.includes(this.userDomain);
    },
    accessGroupOptions() {
      return this.groupOptions(this.accessGroup);
    },
    adminGroupOptions() {
      return this.groupOptions(this.adminGroup);
    },
  },
  watch: {
    userDomain(newDomain, oldDomain) {
      if (newDomain === oldDomain) {
        return;
      }
      if (oldDomain) {
        this.accessGroup = "";
        this.adminGroup = "";
      }
      this.listDomainGroups();
    },
  },
  created() {
    this.getConfiguration();
    this.getStatus();
  },
  beforeRouteEnter(to, from, next) {
    next((vm) => {
      vm.watchQueryData(vm);
      vm.urlCheckInterval = vm.initUrlBindingForApp(vm, vm.q.page);
    });
  },
  beforeRouteLeave(to, from, next) {
    clearInterval(this.urlCheckInterval);
    next();
  },
  methods: {
    goToCertificates() {
      this.core.$router.push("/settings/tls-certificates");
    },
    goToDomains() {
      this.core.$router.push("/domains");
    },
    goToSmarthost() {
      this.core.$router.push("/settings/smarthost");
    },
    groupOptions(selected) {
      // keep the saved group selectable even if the list cannot be loaded
      const groups = new Set(this.domainGroups);
      if (selected) {
        groups.add(selected);
      }
      return [...groups].sort().map((group) => ({
        name: group,
        label: group,
        value: group,
      }));
    },
    async getStatus() {
      this.loading.getStatus = true;
      this.error.getStatus = "";
      const taskAction = "get-status";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.getStatusAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.getStatusCompleted
      );
      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.getStatus = this.getErrorMessage(err);
        this.loading.getStatus = false;
        return;
      }
    },
    getStatusAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.getStatus = this.$t("error.generic_error");
      this.loading.getStatus = false;
    },
    getStatusCompleted(taskContext, taskResult) {
      this.status = taskResult.output;
      this.loading.getStatus = false;
    },
    async getConfiguration() {
      this.loading.getConfiguration = true;
      this.isConfigLoaded = false;
      this.error.getConfiguration = "";
      const taskAction = "get-configuration";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.getConfigurationAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.getConfigurationCompleted
      );
      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.getConfiguration = this.getErrorMessage(err);
        this.loading.getConfiguration = false;
        return;
      }
    },
    getConfigurationAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.getConfiguration = this.$t("error.generic_error");
      this.loading.getConfiguration = false;
    },
    getConfigurationCompleted(taskContext, taskResult) {
      const config = taskResult.output;
      this.host = config.host;
      this.configuredHost = config.host;
      this.isLetsEncryptEnabled = config.lets_encrypt;
      this.isLetsEncryptCurrentlyEnabled = config.lets_encrypt;
      this.hasRoute = config.has_route;
      this.userDomains = config.user_domains_list;
      // the groups must be set before the domain watcher fires
      this.accessGroup = config.access_group;
      this.adminGroup = config.admin_group;
      this.configuredUserDomain = config.user_domain;
      this.userDomain = config.user_domain;
      this.isApiEnabled = config.api_enabled;
      this.refreshMinutes = String(config.refresh_minutes);
      this.isSmarthostEnabled = config.smarthost_enabled;
      // NsComboBox does not refresh its selection when options change
      this.userDomainComboKey++;

      this.isConfigLoaded = true;
      this.loading.getConfiguration = false;
      // A reload after a save must not jump back to the top of the page
      if (!config.host) {
        this.focusElement("host");
      }
    },
    async listDomainGroups() {
      this.domainGroups = [];
      this.error.listDomainGroups = "";
      // a domain out of the cluster has no list, the saved groups stay selectable
      if (!this.userDomain || this.isUserDomainMissing) {
        this.loading.listDomainGroups = false;
        return;
      }
      this.loading.listDomainGroups = true;
      const taskAction = "list-domain-groups";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.listDomainGroupsAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.listDomainGroupsCompleted
      );
      const res = await to(
        this.createClusterTaskForApp({
          action: taskAction,
          data: { domain: this.userDomain },
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.listDomainGroups = this.getErrorMessage(err);
        this.loading.listDomainGroups = false;
        return;
      }
    },
    listDomainGroupsAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.listDomainGroups = this.$t("error.generic_error");
      this.loading.listDomainGroups = false;
    },
    listDomainGroupsCompleted(taskContext, taskResult) {
      // ignore a late answer for a domain that is no longer selected
      if (taskContext.data.domain !== this.userDomain) {
        return;
      }
      this.domainGroups = taskResult.output.groups.map((g) => g.group);
      // NsComboBox does not refresh its selection when options change
      this.accessGroupComboKey++;
      this.adminGroupComboKey++;
      this.loading.listDomainGroups = false;
    },
    validateConfigureModule() {
      this.clearErrors(this);
      this.validationErrorDetails = [];
      this.isSaveRefused = false;
      this.refusedFields = [];
      const refused = [];

      const fail = (field, message) => {
        this.error[field] = message;
        refused.push(field);
      };

      if (!this.host) {
        fail("host", "common.required");
      }
      if (!this.userDomain) {
        fail("user_domain", "common.required");
      }
      if (!refused.length) {
        return true;
      }
      this.showRefusedFields(refused);
      return false;
    },
    configureModuleValidationFailed(validationErrors) {
      this.loading.configureModule = false;
      const refused = [];
      const others = [];
      for (const validationError of validationErrors) {
        if (validationError.details) {
          // Only the certificate request has details, shown under its switch
          this.validationErrorDetails = validationError.details
            .split("\n")
            .filter((detail) => detail.trim() !== "");
          refused.push("lets_encrypt");
          continue;
        }
        const param = validationError.parameter;
        let message = "settings." + validationError.error;
        if (!this.$te(message)) {
          message = "error.validation_error";
        }
        if (this.hasErrorPlace(param)) {
          this.error[param] = message;
          refused.push(param);
        } else if (FIELD_LABELS[param]) {
          others.push(`${this.fieldLabel(param)}: ${this.$t(message)}`);
        } else {
          others.push(this.$t(message));
        }
      }
      this.showRefusedFields(refused, others);
    },
    // Whether the page can show a message next to this field right now
    hasErrorPlace(name) {
      if (name === "lets_encrypt") {
        return false;
      }
      if (["user_domain", "access_group", "admin_group"].includes(name)) {
        return this.userDomainOptions.length > 0;
      }
      return name in FIELD_LABELS;
    },
    fieldLabel(name) {
      const key = FIELD_LABELS[name];
      return name === "lets_encrypt" ? this.core.$t(key) : this.$t(key);
    },
    // Name the refused fields in the bar: they can be out of the screen
    showRefusedFields(names, others = []) {
      const refused = Object.keys(FIELD_LABELS).filter((name) =>
        names.includes(name)
      );
      this.isSaveRefused = true;
      this.refusedFields = refused.map(this.fieldLabel).concat(others);
      if (refused.length) {
        this.goToField(refused[0]);
      }
    },
    goToField(name) {
      // Not nextTick: some components render their message one update later
      setTimeout(() => {
        if (name === "lets_encrypt") {
          this.$refs.certificateError.$el.scrollIntoView({ block: "center" });
        } else {
          const component = this.$refs[name];
          component.focus();
          if (component.$el.contains(document.activeElement)) {
            // An already focused field gets no focus event
            this.showAboveSaveBar(document.activeElement);
          } else {
            // A locked field cannot take the focus
            component.$el.scrollIntoView({ block: "center" });
          }
        }
      });
    },
    // The focus of a press comes in the same task as its mouse down
    markPointerPress(event) {
      // A tap on Save must not stop the scroll to the refused field
      if (this.$refs.saveBar.contains(event.target)) {
        return;
      }
      this.pointerPress = true;
      setTimeout(() => {
        this.pointerPress = false;
      }, 0);
    },
    // The browser takes a field under the bar as visible and does not scroll to it.
    // A press must not scroll: the page would move before the release and the click would be lost
    keepFocusClear(event) {
      const bar = this.$refs.saveBar;
      if (this.pointerPress || !bar || bar.contains(event.target)) {
        return;
      }
      this.showAboveSaveBar(event.target);
    },
    showAboveSaveBar(field) {
      // The error text under the field needs about 4rem
      const bottom = field.getBoundingClientRect().bottom + 64;
      if (bottom <= this.$refs.saveBar.getBoundingClientRect().top) {
        return;
      }
      // Unlike the focus itself, this honours scroll-margin-bottom
      field.scrollIntoView({ block: "nearest" });
      // A field taller than the free space keeps its top in view
      if (field.getBoundingClientRect().top < 0) {
        field.scrollIntoView({ block: "start" });
      }
    },
    async configureModule() {
      // Without the configuration a save would write the default values
      if (!this.isConfigLoaded || !this.validateConfigureModule()) {
        return;
      }

      this.loading.configureModule = true;
      const taskAction = "configure-module";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.configureModuleAborted
      );
      this.core.$root.$once(
        `${taskAction}-validation-failed-${eventId}`,
        this.configureModuleValidationFailed
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.configureModuleCompleted
      );

      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            host: this.host,
            lets_encrypt: this.isLetsEncryptEnabled,
            user_domain: this.userDomain,
            access_group: this.accessGroup || "",
            admin_group: this.adminGroup || "",
            api_enabled: this.isApiEnabled,
            refresh_minutes: parseInt(this.refreshMinutes || "30", 10),
          },
          extra: {
            title: this.$t("settings.instance_configuration", {
              instance: this.instanceName,
            }),
            description: this.$t("settings.configuring"),
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.configureModule = this.getErrorMessage(err);
        this.loading.configureModule = false;
        return;
      }
    },
    configureModuleAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.configureModule = this.$t("error.generic_error");
      this.loading.configureModule = false;
    },
    configureModuleCompleted() {
      this.loading.configureModule = false;
      this.getConfiguration();
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";
.mg-bottom {
  margin-bottom: $spacing-06;
}

.mg-bottom-md {
  margin-bottom: $spacing-05;
}

.maxwidth {
  max-width: 38rem;
}

.settings-form {
  margin-bottom: 0;
}

.settings-section {
  display: flex;
  gap: $spacing-09;
  margin-bottom: $spacing-07;
  padding: $spacing-07;
}

.section-intro {
  // Same width in every tile: a long title wraps instead of widening the column
  flex: 0 0 15rem;
  min-width: 0;
  overflow-wrap: break-word;
  hyphens: auto;

  h3 {
    margin-bottom: $spacing-03;
  }

  p {
    color: $text-02;
  }
}

.section-body {
  flex: 1 1 0;
  min-width: 0;
}

// Sticky stops at its parent, so the bar is a direct child of the form
.save-bar {
  position: sticky;
  bottom: 0;
  // under the tooltips (6000) and list menus (9100)
  z-index: 10;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: $spacing-05;
  padding: $spacing-05 $spacing-07;
  background-color: $ui-02;
  border-top: 1px solid $ui-03;
}

.save-bar .save-error {
  flex: 1 1 20rem;
  max-width: none;
  // The notification style has a bottom margin of its own
  margin: 0;
}

// Carbon gives a notification 18rem at least: too wide for a phone
.settings-form ::v-deep .bx--inline-notification {
  min-width: 0;
}

// Without it the browser sees a field under the bar as visible and does not scroll
.settings-form ::v-deep * {
  scroll-margin-bottom: 10rem;
}

// The bar is higher on a phone while the error shows
.settings-form.save-failed ::v-deep * {
  scroll-margin-bottom: 17rem;
}

.settings-form .save-bar ::v-deep * {
  scroll-margin-bottom: 0;
}

@media (max-width: 55.98rem) {
  .settings-section {
    gap: $spacing-07;
    padding: $spacing-06;
  }

  .section-intro {
    flex-basis: 10rem;
  }
}

@media (max-width: 41.98rem) {
  .settings-section {
    flex-direction: column;
    gap: $spacing-05;
    padding: $spacing-05;
  }

  .section-intro,
  .section-body {
    flex: none;
  }

  .save-bar {
    padding: $spacing-05;
  }
}
</style>
