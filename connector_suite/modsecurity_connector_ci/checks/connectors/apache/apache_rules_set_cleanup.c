/*
 * Exercise Apache directory-configuration RulesSet cleanup against real APR
 * pool lifecycles. The native RulesSet API and common-config merge are
 * deterministic in-process stubs, so the test isolates connector ownership
 * without requiring a live ModSecurity engine. The locking tests let two
 * threads meet inside these stubs. They prove which native calls exclude each
 * other while the library uses its process-wide log file table.
 */

/* Test assertions may carry required side effects; keep assert() active
 * even when a build defines NDEBUG. */
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

#include "mod_security3.h"


enum
{
    MAX_FAKE_RULES_SETS = 16,
    /* A correct lock makes the first caller wait this long for nothing. */
    EXCLUSIVE_WAIT_MS = 100,
    /* Parallel calls meet at once; the limit only ends a hanging test. */
    SHARED_WAIT_MS = 10000
};


typedef struct
{
    unsigned int cleanup_calls;
} fake_rules_set;


static fake_rules_set fake_rules_sets[MAX_FAKE_RULES_SETS];
static unsigned int create_attempts;
static unsigned int created_rules_sets;
static unsigned int native_cleanup_calls;
static unsigned int rules_merge_calls;
static unsigned int rules_merge_fail_on_call;
static unsigned int config_merge_calls;
static unsigned int config_validate_calls;
static int next_create_returns_null;
static int config_merge_returns_failure;

/* Two threads meet inside the native stubs. The first one waits there for the
 * second one, which starts its call only after the first one has arrived. */
enum meeting_role
{
    ROLE_NONE,
    ROLE_FIRST,
    ROLE_SECOND
};

static _Thread_local enum meeting_role meeting_role;
static atomic_int first_inside;
static atomic_int second_inside;
static int meeting_wait_ms;
static int calls_met;


void *msc_hook_create_config_directory(apr_pool_t *mp, char *path);
void *msc_hook_merge_config_directory(apr_pool_t *mp, void *parent,
    void *child);


static void sleep_one_ms(void)
{
    const struct timespec pause = { .tv_sec = 0, .tv_nsec = 1000000L };

    (void)nanosleep(&pause, NULL);
}


/* Every native stub that uses the log file table calls this function. */
static void use_log_file_table(void)
{
    const enum meeting_role role = meeting_role;

    /* One operation can enter the library twice; only its first call counts. */
    meeting_role = ROLE_NONE;
    if (role == ROLE_SECOND)
    {
        atomic_store(&second_inside, 1);
    }
    else if (role == ROLE_FIRST)
    {
        atomic_store(&first_inside, 1);
        for (int waited = 0; waited < meeting_wait_ms &&
            atomic_load(&second_inside) == 0; waited++)
        {
            sleep_one_ms();
        }
        calls_met = atomic_load(&second_inside);
    }
}


static fake_rules_set *fake_rules_set_from_native(const RulesSet *rules)
{

    assert(rules != NULL);
    for (unsigned int index = 0U; index < created_rules_sets; index++)
    {
        if (rules == (RulesSet *)(void *)&fake_rules_sets[index])
        {
            return &fake_rules_sets[index];
        }
    }

    assert(!"unexpected RulesSet passed to lifecycle stub");
    return NULL;
}


static void reset_observations(void)
{
    memset(fake_rules_sets, 0, sizeof(fake_rules_sets));
    create_attempts = 0U;
    created_rules_sets = 0U;
    native_cleanup_calls = 0U;
    rules_merge_calls = 0U;
    rules_merge_fail_on_call = 0U;
    config_merge_calls = 0U;
    config_validate_calls = 0U;
    next_create_returns_null = 0;
    config_merge_returns_failure = 0;
}


RulesSet *msc_create_rules_set(void)
{
    fake_rules_set *rules;

    create_attempts++;
    if (next_create_returns_null != 0)
    {
        next_create_returns_null = 0;
        return NULL;
    }

    assert(created_rules_sets < MAX_FAKE_RULES_SETS);
    rules = &fake_rules_sets[created_rules_sets];
    created_rules_sets++;
    return (RulesSet *)(void *)rules;
}


int msc_rules_cleanup(RulesSet *rules)
{
    fake_rules_set *fake = fake_rules_set_from_native(rules);

    use_log_file_table();
    assert(fake->cleanup_calls == 0U);
    fake->cleanup_calls++;
    native_cleanup_calls++;
    return 0;
}


int msc_rules_merge(RulesSet *rules_dst, RulesSet *rules_from,
    const char **error)
{
    assert(rules_dst != NULL);
    assert(rules_from != NULL);
    use_log_file_table();
    rules_merge_calls++;
    if (rules_merge_fail_on_call == rules_merge_calls)
    {
        if (error != NULL)
        {
            *error = "forced RulesSet merge failure";
        }
        return -1;
    }
    return 0;
}


void msconnector_config_init(msconnector_config *config)
{
    assert(config != NULL);
    memset(config, 0, sizeof(*config));
}


int msconnector_config_merge(msconnector_config *out,
    const msconnector_config *parent, const msconnector_config *child)
{
    assert(out != NULL);
    config_merge_calls++;
    if (config_merge_returns_failure != 0)
    {
        return 0;
    }

    if (child != NULL)
    {
        *out = *child;
    }
    else if (parent != NULL)
    {
        *out = *parent;
    }
    else
    {
        msconnector_config_init(out);
    }
    return 1;
}


int msconnector_config_validate(const msconnector_config *config, char *error,
    size_t error_len)
{
    assert(config != NULL);
    config_validate_calls++;
    if (error != NULL && error_len > 0U)
    {
        error[0] = '\0';
    }
    return 1;
}


/* Error logging is outside this lifecycle contract. GNU ld redirects all
 * production log calls to this fixed-signature no-op through --wrap. */
void __wrap_ap_log_perror_(void)
{
    /* The harness asserts lifecycle ownership, not Apache log output. */
}


/* Stubs of the native calls that can write the debug or the audit log. */
static Transaction *fake_transaction(void)
{
    static int storage;

    return (Transaction *)(void *)&storage;
}


Transaction *msc_new_transaction(ModSecurity *ms, RulesSet *rules,
    void *logCbData)
{
    (void)ms;
    (void)rules;
    (void)logCbData;
    use_log_file_table();
    return fake_transaction();
}


Transaction *msc_new_transaction_with_id(ModSecurity *ms, RulesSet *rules,
    const char *id, void *logCbData)
{
    (void)ms;
    (void)rules;
    (void)id;
    (void)logCbData;
    use_log_file_table();
    return fake_transaction();
}


int msc_process_connection(Transaction *transaction, const char *client,
    int cPort, const char *server, int sPort)
{
    (void)transaction;
    (void)client;
    (void)cPort;
    (void)server;
    (void)sPort;
    use_log_file_table();
    return 1;
}


int msc_process_uri(Transaction *transaction, const char *uri,
    const char *protocol, const char *http_version)
{
    (void)transaction;
    (void)uri;
    (void)protocol;
    (void)http_version;
    use_log_file_table();
    return 1;
}


int msc_process_request_headers(Transaction *transaction)
{
    (void)transaction;
    use_log_file_table();
    return 1;
}


int msc_append_request_body(Transaction *transaction,
    const unsigned char *body, size_t size)
{
    (void)transaction;
    (void)body;
    (void)size;
    use_log_file_table();
    return 1;
}


int msc_process_request_body(Transaction *transaction)
{
    (void)transaction;
    use_log_file_table();
    return 1;
}


int msc_process_response_headers(Transaction *transaction, int code,
    const char *protocol)
{
    (void)transaction;
    (void)code;
    (void)protocol;
    use_log_file_table();
    return 1;
}


int msc_append_response_body(Transaction *transaction,
    const unsigned char *body, size_t size)
{
    (void)transaction;
    (void)body;
    (void)size;
    use_log_file_table();
    return 1;
}


int msc_process_response_body(Transaction *transaction)
{
    (void)transaction;
    use_log_file_table();
    return 1;
}


int msc_process_logging(Transaction *transaction)
{
    (void)transaction;
    use_log_file_table();
    return 1;
}


/* From here on the names above mean what the connector sources call. An older
 * connector without this header calls the library directly and must fail. */
#if __has_include("msc_native_log.h")
#include "msc_native_log.h"
#endif


static msc_conf_t *create_config(apr_pool_t *pool)
{
    msc_conf_t *config = (msc_conf_t *)msc_hook_create_config_directory(pool,
        NULL);

    assert(config != NULL);
    assert(config->rules_set != NULL);
    return config;
}


static void test_non_null_configs_clean_once_per_pool(void)
{
    apr_pool_t *first_pool;
    apr_pool_t *second_pool;
    const msc_conf_t *first;
    const msc_conf_t *second;

    reset_observations();
    assert(apr_pool_create(&first_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&second_pool, NULL) == APR_SUCCESS);
    first = create_config(first_pool);
    second = create_config(second_pool);
    assert(first->rules_set != second->rules_set);
    assert(create_attempts == 2U);
    assert(created_rules_sets == 2U);

    apr_pool_destroy(first_pool);
    assert(native_cleanup_calls == 1U);
    assert(fake_rules_sets[0].cleanup_calls == 1U);
    assert(fake_rules_sets[1].cleanup_calls == 0U);

    apr_pool_destroy(second_pool);
    assert(native_cleanup_calls == 2U);
    assert(fake_rules_sets[1].cleanup_calls == 1U);
}


static void test_null_rules_set_never_registers_cleanup(void)
{
    apr_pool_t *pool;

    reset_observations();
    next_create_returns_null = 1;
    assert(apr_pool_create(&pool, NULL) == APR_SUCCESS);
    assert(msc_hook_create_config_directory(pool, NULL) == NULL);
    assert(create_attempts == 1U);
    assert(created_rules_sets == 0U);
    apr_pool_destroy(pool);
    assert(native_cleanup_calls == 0U);
}


static void test_pool_clear_does_not_repeat_rules_set_cleanup(void)
{
    apr_pool_t *pool;

    reset_observations();
    assert(apr_pool_create(&pool, NULL) == APR_SUCCESS);
    (void)create_config(pool);
    apr_pool_clear(pool);
    assert(native_cleanup_calls == 1U);
    assert(fake_rules_sets[0].cleanup_calls == 1U);
    apr_pool_destroy(pool);
    assert(native_cleanup_calls == 1U);
}


static void test_successful_merge_has_its_own_pool_owned_rules_set(void)
{
    apr_pool_t *parent_pool;
    apr_pool_t *child_pool;
    apr_pool_t *merged_pool;
    msc_conf_t *parent;
    msc_conf_t *child;
    const msc_conf_t *merged;

    reset_observations();
    assert(apr_pool_create(&parent_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&child_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&merged_pool, NULL) == APR_SUCCESS);
    parent = create_config(parent_pool);
    child = create_config(child_pool);
    merged = (msc_conf_t *)msc_hook_merge_config_directory(merged_pool, parent,
        child);
    assert(merged != NULL);
    assert(merged->rules_set != parent->rules_set);
    assert(merged->rules_set != child->rules_set);
    assert(created_rules_sets == 3U);
    assert(rules_merge_calls == 2U);
    assert(config_merge_calls == 1U);

    apr_pool_destroy(merged_pool);
    assert(native_cleanup_calls == 1U);
    apr_pool_destroy(parent_pool);
    assert(native_cleanup_calls == 2U);
    apr_pool_destroy(child_pool);
    assert(native_cleanup_calls == 3U);
}


static void test_rules_merge_error_keeps_new_rules_set_pool_owned(void)
{
    apr_pool_t *parent_pool;
    apr_pool_t *child_pool;
    apr_pool_t *merged_pool;
    msc_conf_t *parent;
    msc_conf_t *child;

    reset_observations();
    rules_merge_fail_on_call = 1U;
    assert(apr_pool_create(&parent_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&child_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&merged_pool, NULL) == APR_SUCCESS);
    parent = create_config(parent_pool);
    child = create_config(child_pool);
    assert(msc_hook_merge_config_directory(merged_pool, parent, child) == NULL);
    assert(created_rules_sets == 3U);
    assert(rules_merge_calls == 1U);

    apr_pool_destroy(merged_pool);
    assert(native_cleanup_calls == 1U);
    apr_pool_destroy(parent_pool);
    assert(native_cleanup_calls == 2U);
    apr_pool_destroy(child_pool);
    assert(native_cleanup_calls == 3U);
}


static void test_second_rules_merge_error_keeps_new_rules_set_pool_owned(void)
{
    apr_pool_t *parent_pool;
    apr_pool_t *child_pool;
    apr_pool_t *merged_pool;
    msc_conf_t *parent;
    msc_conf_t *child;

    reset_observations();
    rules_merge_fail_on_call = 2U;
    assert(apr_pool_create(&parent_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&child_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&merged_pool, NULL) == APR_SUCCESS);
    parent = create_config(parent_pool);
    child = create_config(child_pool);
    assert(msc_hook_merge_config_directory(merged_pool, parent, child) == NULL);
    assert(created_rules_sets == 3U);
    assert(rules_merge_calls == 2U);

    apr_pool_destroy(merged_pool);
    assert(native_cleanup_calls == 1U);
    apr_pool_destroy(parent_pool);
    assert(native_cleanup_calls == 2U);
    apr_pool_destroy(child_pool);
    assert(native_cleanup_calls == 3U);
}


static void test_common_config_error_keeps_new_rules_set_pool_owned(void)
{
    apr_pool_t *parent_pool;
    apr_pool_t *child_pool;
    apr_pool_t *merged_pool;
    msc_conf_t *parent;
    msc_conf_t *child;

    reset_observations();
    config_merge_returns_failure = 1;
    assert(apr_pool_create(&parent_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&child_pool, NULL) == APR_SUCCESS);
    assert(apr_pool_create(&merged_pool, NULL) == APR_SUCCESS);
    parent = create_config(parent_pool);
    child = create_config(child_pool);
    assert(msc_hook_merge_config_directory(merged_pool, parent, child) == NULL);
    assert(created_rules_sets == 3U);
    assert(rules_merge_calls == 2U);
    assert(config_merge_calls == 1U);
    assert(config_validate_calls == 1U);

    apr_pool_destroy(merged_pool);
    assert(native_cleanup_calls == 1U);
    apr_pool_destroy(parent_pool);
    assert(native_cleanup_calls == 2U);
    apr_pool_destroy(child_pool);
    assert(native_cleanup_calls == 3U);
}


typedef struct
{
    apr_pool_t *pool;
    msc_conf_t *parent;
    msc_conf_t *child;
} operation_input;

typedef void (*operation_function)(const operation_input *input);

typedef struct
{
    const char *name;
    operation_function run;
} operation;

typedef struct
{
    const operation *selected;
    operation_input input;
} operation_thread;


static void run_merge(const operation_input *input)
{
    assert(msc_hook_merge_config_directory(input->pool, input->parent,
        input->child) != NULL);
}


static void run_cleanup(const operation_input *input)
{
    apr_pool_clear(input->pool);
}


static void run_new_transaction(const operation_input *input)
{
    assert(msc_new_transaction(NULL, input->parent->rules_set, NULL) != NULL);
}


static void run_new_transaction_with_id(const operation_input *input)
{
    assert(msc_new_transaction_with_id(NULL, input->parent->rules_set, "id",
        NULL) != NULL);
}


static void run_connection(const operation_input *input)
{
    (void)input;
    assert(msc_process_connection(fake_transaction(), "", 0, "", 0) == 1);
}


static void run_uri(const operation_input *input)
{
    (void)input;
    assert(msc_process_uri(fake_transaction(), "/", "GET", "1.1") == 1);
}


static void run_request_headers(const operation_input *input)
{
    (void)input;
    assert(msc_process_request_headers(fake_transaction()) == 1);
}


static void run_append_request_body(const operation_input *input)
{
    (void)input;
    assert(msc_append_request_body(fake_transaction(),
        (const unsigned char *)"", 0U) == 1);
}


static void run_request_body(const operation_input *input)
{
    (void)input;
    assert(msc_process_request_body(fake_transaction()) == 1);
}


static void run_response_headers(const operation_input *input)
{
    (void)input;
    assert(msc_process_response_headers(fake_transaction(), 200, "") == 1);
}


static void run_append_response_body(const operation_input *input)
{
    (void)input;
    assert(msc_append_response_body(fake_transaction(),
        (const unsigned char *)"", 0U) == 1);
}


static void run_response_body(const operation_input *input)
{
    (void)input;
    assert(msc_process_response_body(fake_transaction()) == 1);
}


static void run_logging(const operation_input *input)
{
    (void)input;
    assert(msc_process_logging(fake_transaction()) == 1);
}


/* These two change the table. */
static const operation table_changes[] = {
    { "rules set merge", run_merge },
    { "rules set cleanup", run_cleanup }
};

/* These only read it, so they may run in parallel. */
static const operation table_reads[] = {
    { "msc_new_transaction", run_new_transaction },
    { "msc_new_transaction_with_id", run_new_transaction_with_id },
    { "msc_process_connection", run_connection },
    { "msc_process_uri", run_uri },
    { "msc_process_request_headers", run_request_headers },
    { "msc_append_request_body", run_append_request_body },
    { "msc_process_request_body", run_request_body },
    { "msc_process_response_headers", run_response_headers },
    { "msc_append_response_body", run_append_response_body },
    { "msc_process_response_body", run_response_body },
    { "msc_process_logging", run_logging }
};


static void *run_second_operation(void *data)
{
    const operation_thread *thread = (const operation_thread *)data;

    while (atomic_load(&first_inside) == 0)
    {
        sleep_one_ms();
    }
    meeting_role = ROLE_SECOND;
    thread->selected->run(&thread->input);
    return NULL;
}


static operation_input create_operation_input(apr_pool_t *shared_pool,
    msc_conf_t *parent, msc_conf_t *child)
{
    operation_input input = { .parent = parent, .child = child };

    assert(apr_pool_create(&input.pool, shared_pool) == APR_SUCCESS);
    /* The pool owns one rules set, so that clearing it reaches the library. */
    (void)create_config(input.pool);
    return input;
}


/* Return nonzero when both operations were inside the library together. */
static int operations_meet(const operation *first, const operation *second,
    int wait_ms)
{
    apr_pool_t *pool;
    msc_conf_t *parent;
    msc_conf_t *child;
    operation_input first_input;
    operation_thread second_thread;
    pthread_t thread;

    reset_observations();
    atomic_store(&first_inside, 0);
    atomic_store(&second_inside, 0);
    meeting_wait_ms = wait_ms;
    calls_met = 0;
    assert(apr_pool_create(&pool, NULL) == APR_SUCCESS);
    parent = create_config(pool);
    child = create_config(pool);
    first_input = create_operation_input(pool, parent, child);
    second_thread.selected = second;
    second_thread.input = create_operation_input(pool, parent, child);

    assert(pthread_create(&thread, NULL, run_second_operation,
        &second_thread) == 0);
    meeting_role = ROLE_FIRST;
    first->run(&first_input);
    assert(pthread_join(thread, NULL) == 0);
    assert(atomic_load(&first_inside) == 1);
    assert(atomic_load(&second_inside) == 1);
    apr_pool_destroy(pool);
    return calls_met;
}


static unsigned int count_forbidden_meetings(const operation *first,
    const operation *second)
{
    if (operations_meet(first, second, EXCLUSIVE_WAIT_MS) == 0)
    {
        return 0U;
    }
    fprintf(stderr,
        "FAIL: %s and %s use the log file table at the same time\n",
        first->name, second->name);
    return 1U;
}


static unsigned int test_table_changes_exclude_every_other_use(void)
{
    const size_t changes = sizeof(table_changes) / sizeof(table_changes[0]);
    const size_t reads = sizeof(table_reads) / sizeof(table_reads[0]);
    unsigned int failures = 0U;

    for (size_t change = 0U; change < changes; change++)
    {
        for (size_t other = 0U; other < changes; other++)
        {
            failures += count_forbidden_meetings(&table_changes[change],
                &table_changes[other]);
        }
        for (size_t read = 0U; read < reads; read++)
        {
            failures += count_forbidden_meetings(&table_reads[read],
                &table_changes[change]);
        }
    }
    return failures;
}


static unsigned int test_table_reads_run_in_parallel(void)
{
    if (operations_meet(&table_reads[0], &table_reads[0], SHARED_WAIT_MS) != 0)
    {
        return 0U;
    }
    fputs("FAIL: native calls of two requests wait for each other\n", stderr);
    return 1U;
}


int main(void)
{
    unsigned int failures;

    assert(apr_initialize() == APR_SUCCESS);

    test_non_null_configs_clean_once_per_pool();
    test_null_rules_set_never_registers_cleanup();
    test_pool_clear_does_not_repeat_rules_set_cleanup();
    test_successful_merge_has_its_own_pool_owned_rules_set();
    test_rules_merge_error_keeps_new_rules_set_pool_owned();
    test_second_rules_merge_error_keeps_new_rules_set_pool_owned();
    test_common_config_error_keeps_new_rules_set_pool_owned();
    failures = test_table_changes_exclude_every_other_use();
    failures += test_table_reads_run_in_parallel();

    apr_terminate();
    if (failures != 0U)
    {
        return 1;
    }
    puts("PASS: Apache RulesSet cleanup APR lifecycle harness");
    return 0;
}
