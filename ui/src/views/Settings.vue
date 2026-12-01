<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("settings.title") }}</h2>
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
    <cv-form @submit.prevent="configureModule">
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-sm">{{ $t("settings.web_access") }}</h4>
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
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-md">{{ $t("settings.authentication") }}</h4>
            <NsInlineNotification
              v-if="!loading.getConfiguration && !userDomainOptions.length"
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
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-md">{{ $t("settings.feeds") }}</h4>
            <NsComboBox
              :key="refreshComboKey"
              v-model="refreshMinutes"
              :title="$t('settings.refresh_minutes')"
              :label="$t('settings.choose_refresh_minutes')"
              :options="refreshOptions"
              :invalid-message="$t(error.refresh_minutes)"
              :disabled="stillLoading"
              class="mg-bottom maxwidth"
              ref="refresh_minutes"
            />
            <NsToggle
              value="api_enabled"
              :label="$t('settings.api_enabled')"
              v-model="isApiEnabled"
              :disabled="stillLoading"
            >
              <template #tooltip>
                {{ $t("settings.api_enabled_tooltip") }}
              </template>
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsInlineNotification
              v-if="isApiEnabled"
              kind="info"
              :title="$t('settings.api_password_title')"
              :description="$t('settings.api_password_description')"
              :showCloseButton="false"
              class="maxwidth"
            />
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-sm">{{ $t("settings.email") }}</h4>
            <NsInlineNotification
              v-if="!loading.getConfiguration && !isSmarthostEnabled"
              kind="info"
              :title="$t('settings.no_smarthost_title')"
              :description="$t('settings.no_smarthost_description')"
              :actionLabel="$t('settings.go_to_smarthost')"
              @action="goToSmarthost"
              :showCloseButton="false"
              class="maxwidth"
            />
            <p v-else class="section-description">
              {{
                $t("settings.smarthost_description", { sender: senderAddress })
              }}
            </p>
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <NsInlineNotification
            v-if="error.configureModule"
            kind="error"
            :title="$t('action.configure-module')"
            :description="error.configureModule"
            :showCloseButton="false"
          />
          <NsInlineNotification
            v-if="error.getStatus"
            kind="error"
            :title="$t('action.get-status')"
            :description="error.getStatus"
            :showCloseButton="false"
          />
          <NsInlineNotification
            v-if="validationErrorDetails.length"
            kind="error"
            :title="core.$t('apps_lets_encrypt.cannot_obtain_certificate')"
            :showCloseButton="false"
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
          <NsButton
            kind="primary"
            :icon="Save20"
            :loading="loading.configureModule"
            :disabled="stillLoading || !userDomainOptions.length"
            >{{ $t("settings.save") }}</NsButton
          >
        </cv-column>
      </cv-row>
    </cv-form>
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
      host: "",
      configuredHost: "",
      isLetsEncryptEnabled: false,
      isLetsEncryptCurrentlyEnabled: false,
      hasRoute: true,
      userDomain: "",
      userDomains: [],
      accessGroup: "",
      domainGroups: [],
      userDomainComboKey: 0,
      accessGroupComboKey: 0,
      adminGroup: "",
      adminGroupComboKey: 0,
      // empty until the configuration loads, or the combo box shows the raw value
      refreshMinutes: "",
      refreshComboKey: 0,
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
      return (
        this.loading.getConfiguration ||
        this.loading.configureModule ||
        this.loading.getStatus
      );
    },
    isRouteMissing() {
      // a first configuration has no route yet: only a saved host without route means a clone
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
      return this.userDomains.map((domain) => ({
        name: domain,
        label: domain,
        value: domain,
      }));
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
      // a deleted domain must be chosen again
      this.userDomain = config.user_domains_list.includes(config.user_domain)
        ? config.user_domain
        : "";
      this.isApiEnabled = config.api_enabled;
      this.refreshMinutes = String(config.refresh_minutes);
      this.isSmarthostEnabled = config.smarthost_enabled;
      // NsComboBox does not refresh its selection when options change
      this.userDomainComboKey++;
      this.refreshComboKey++;

      this.loading.getConfiguration = false;
      this.focusElement("host");
    },
    async listDomainGroups() {
      this.domainGroups = [];
      this.error.listDomainGroups = "";
      if (!this.userDomain) {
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
      let isValidationOk = true;

      const fail = (field, message) => {
        this.error[field] = message;
        if (isValidationOk) {
          this.focusElement(field);
        }
        isValidationOk = false;
      };

      if (!this.host) {
        fail("host", "common.required");
      }
      if (!this.userDomain) {
        fail("user_domain", "common.required");
      }
      return isValidationOk;
    },
    configureModuleValidationFailed(validationErrors) {
      this.loading.configureModule = false;
      let focusAlreadySet = false;
      for (const validationError of validationErrors) {
        const param = validationError.parameter;
        if (validationError.details) {
          this.validationErrorDetails = validationError.details
            .split("\n")
            .filter((detail) => detail.trim() !== "");
        } else {
          this.error[param] = this.$t("settings." + validationError.error);
          if (!focusAlreadySet) {
            this.focusElement(param);
            focusAlreadySet = true;
          }
        }
      }
    },
    async configureModule() {
      if (!this.validateConfigureModule()) {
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

.mg-bottom-sm {
  margin-bottom: $spacing-03;
}

.section-description {
  max-width: 38rem;
  margin-bottom: $spacing-06;
  color: $text-02;
}

.maxwidth {
  max-width: 38rem;
}
</style>
