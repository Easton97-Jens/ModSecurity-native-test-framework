/* Framework-owned native regression definitions. Product source is supplied explicitly by the runner. */

#include <fcntl.h>
#include <unistd.h>

/* The engine loads rules from files only, as the HTX filter does. */
static int self_test_write_rules(char *path, size_t path_size, const char *rules_text) {
    const char *directory = getenv("TMPDIR");
    const size_t length = strlen(rules_text);
    int fd;
    int written;

    if (directory == 0 || directory[0] == '\0') {
        directory = "/tmp";
    }
    written = snprintf(path, path_size, "%s/haproxy-binding-self-test-%ld.conf",
        directory, (long)getpid());
    if (written < 0 || (size_t)written >= path_size) {
        return -1;
    }
    fd = open(path, O_WRONLY | O_CREAT | O_EXCL, 0600);
    if (fd < 0) {
        return -1;
    }
    if (write(fd, rules_text, length) != (ssize_t)length) {
        (void)close(fd);
        (void)unlink(path);
        return -1;
    }
    return close(fd);
}

/* Runs one request through the same entry points as the HTX filter. A blocked
 * request must also finish its logging phase without an error. */
static int self_test_eval_request(
        const haproxy_modsecurity_request *request,
        const char *preamble_file,
        const char *rules_text,
        haproxy_modsecurity_decision *decision) {
    char rules_path[HAPROXY_PATH_LIMIT];
    haproxy_modsecurity_engine_config config;
    haproxy_modsecurity_engine *engine = 0;
    haproxy_modsecurity_transaction *transaction = 0;
    int rc;

    if (self_test_write_rules(rules_path, sizeof(rules_path), rules_text) != 0) {
        init_decision(decision, 0);
        copy_message(decision->log_message, sizeof(decision->log_message),
            "self-test rules file could not be written");
        return 1;
    }
    memset(&config, 0, sizeof(config));
    config.modsecurity_conf = preamble_file;
    config.rules_file = rules_path;
    rc = haproxy_modsecurity_engine_create(&config, &engine, decision);
    (void)unlink(rules_path);
    if (rc != 0) {
        return rc;
    }
    rc = haproxy_modsecurity_transaction_begin_request_with_profile(engine, request,
        "haproxy-htx", decision, &transaction);
    if (rc == 0 && decision->disruptive == 0) {
        if (request->body_len > 0U) {
            rc = haproxy_modsecurity_transaction_append_request_body_chunk(transaction,
                request->body, request->body_len, decision);
        }
        /* A decision while appending becomes final only at the end of the body. */
        if (rc == 0) {
            rc = haproxy_modsecurity_transaction_finish_request_body(transaction, decision);
        }
    }
    if (rc == 0 && decision->disruptive != 0) {
        haproxy_modsecurity_decision finished = *decision;

        rc = haproxy_modsecurity_transaction_finish_with_decision(transaction, &finished);
        if (rc != 0) {
            *decision = finished;
        }
    } else {
        haproxy_modsecurity_transaction_abort(transaction);
    }
    haproxy_modsecurity_engine_destroy(engine);
    return rc;
}

static int self_test_phase1_header_eval(
        const char *test_header_value,
        haproxy_modsecurity_decision *decision) {
    static const char rules_text[] =
        "SecRuleEngine On\n"
        "SecRequestBodyAccess Off\n"
        "SecRule REQUEST_HEADERS:X-Haproxy-ModSecurity-Test "
        "\"@streq block\" "
        "\"id:1000001,phase:1,deny,status:403,"
        "msg:'HAProxy ModSecurity binding self-test block'\"\n";
    haproxy_modsecurity_header headers[2];
    haproxy_modsecurity_request request;

    headers[0].name = "Host";
    headers[0].value = "localhost";
    headers[1].name = "X-Haproxy-ModSecurity-Test";
    headers[1].value = test_header_value;
    memset(&request, 0, sizeof(request));
    request.method = "GET";
    request.http_version = "1.1";
    request.uri = "/haproxy-binding-self-test";
    request.client_ip = "192.0.2.10";
    request.client_port = 12345;
    request.server_ip = "198.51.100.20";
    request.server_port = 8080;
    request.headers = headers;
    request.header_count = 2U;
    return self_test_eval_request(&request, 0, rules_text, decision);
}

static int self_test_crs_eval(
        const char *uri,
        const char *crs_preamble_file,
        haproxy_modsecurity_decision *decision) {
    static const char rules_text[] =
        "SecRuleEngine On\n"
        "SecAction \"id:199901,phase:2,pass,nolog\"\n";
    haproxy_modsecurity_header headers[1];
    haproxy_modsecurity_request request;

    if (!file_exists(crs_preamble_file)) {
        init_decision(decision, 0);
        copy_message(decision->log_message, sizeof(decision->log_message),
            "CRS preamble file is missing");
        return 1;
    }
    headers[0].name = "Host";
    headers[0].value = "localhost";
    memset(&request, 0, sizeof(request));
    request.method = "GET";
    request.http_version = "1.1";
    request.uri = uri;
    request.client_ip = "192.0.2.10";
    request.client_port = 12345;
    request.server_ip = "198.51.100.20";
    request.server_port = 8080;
    request.headers = headers;
    request.header_count = 1U;
    return self_test_eval_request(&request, crs_preamble_file, rules_text, decision);
}

int haproxy_modsecurity_phase1_header_self_test(
        haproxy_modsecurity_decision *decision) {
    int rc;

    rc = self_test_phase1_header_eval("block", decision);
    if (rc != 0) {
        return rc;
    }
    if (decision != 0 && decision->disruptive != 0 &&
            decision->status == HAPROXY_MODSECURITY_EXPECTED_STATUS &&
            decision->rule_id == 1000001) {
        haproxy_modsecurity_decision allowed;

        rc = self_test_phase1_header_eval("allow", &allowed);
        if (rc == 0 && allowed.disruptive == 0 && allowed.rule_id == 0) {
            return 0;
        }
        snprintf(decision->log_message, sizeof(decision->log_message),
            "expected an allowed phase-1 request, got rc=%d disruptive=%d rule_id=%d",
            rc, allowed.disruptive, allowed.rule_id);
        return 1;
    }
    if (decision != 0) {
        snprintf(decision->log_message, sizeof(decision->log_message),
            "expected disruptive status %d and Rule-ID 1000001, got disruptive=%d status=%d rule_id=%d",
            HAPROXY_MODSECURITY_EXPECTED_STATUS, decision->disruptive,
            decision->status, decision->rule_id);
    }
    return 1;
}

static int haproxy_modsecurity_request_body_eval(
        const char *uri,
        const char *rules_text,
        haproxy_modsecurity_decision *decision) {
    static const unsigned char body[] = "token=block";
    haproxy_modsecurity_header headers[3];
    haproxy_modsecurity_request request;

    headers[0].name = "Host";
    headers[0].value = "localhost";
    headers[1].name = "Content-Type";
    headers[1].value = "application/x-www-form-urlencoded";
    headers[2].name = "Content-Length";
    headers[2].value = "11";
    memset(&request, 0, sizeof(request));
    request.method = "POST";
    request.http_version = "1.1";
    request.uri = uri;
    request.client_ip = "192.0.2.10";
    request.client_port = 12345;
    request.server_ip = "198.51.100.20";
    request.server_port = 8080;
    request.headers = headers;
    request.header_count = 3U;
    request.body = body;
    request.body_len = (unsigned int)(sizeof(body) - 1U);
    return self_test_eval_request(&request, 0, rules_text, decision);
}

static int haproxy_modsecurity_request_body_limit_self_test(
        haproxy_modsecurity_decision *decision) {
    static const char rules_text[] =
        "SecRuleEngine On\n"
        "SecRequestBodyAccess On\n"
        "SecRequestBodyLimit 8\n"
        "SecRequestBodyNoFilesLimit 8\n"
        "SecRequestBodyLimitAction Reject\n";
    int rc;

    rc = haproxy_modsecurity_request_body_eval(
        "/haproxy-binding-request-body-limit-self-test", rules_text, decision);
    if (rc != 0) {
        return rc;
    }
    if (decision != 0 && decision->phase == 2 && decision->disruptive != 0 &&
            decision->body_limit != 0 && decision->status == 403 &&
            decision->rule_id == 0 && strcmp(decision->action, "deny") == 0 &&
            decision->redirect_url[0] == '\0') {
        return 0;
    }
    if (decision != 0) {
        snprintf(decision->log_message, sizeof(decision->log_message),
            "expected native request-body-limit deny status 403 without Rule-ID, got phase=%d disruptive=%d body_limit=%d status=%d rule_id=%d",
            decision->phase, decision->disruptive, decision->body_limit,
            decision->status, decision->rule_id);
    }
    return 1;
}

int haproxy_modsecurity_request_body_self_test(
        haproxy_modsecurity_decision *decision) {
    static const char rules_text[] =
        "SecRuleEngine On\n"
        "SecRequestBodyAccess On\n"
        "SecRequestBodyLimit 1048576\n"
        "SecRequestBodyNoFilesLimit 1048576\n"
        "SecRequestBodyLimitAction Reject\n"
        "SecRule ARGS:token \"@streq block\" "
        "\"id:1000002,phase:2,deny,status:403,"
        "msg:'HAProxy ModSecurity binding request-body self-test block'\"\n";
    static const unsigned char body[] = "token=block";
    haproxy_modsecurity_header headers[3];
    haproxy_modsecurity_request request;
    int rc;

    headers[0].name = "Host";
    headers[0].value = "localhost";
    headers[1].name = "Content-Type";
    headers[1].value = "application/x-www-form-urlencoded";
    headers[2].name = "Content-Length";
    headers[2].value = "11";
    memset(&request, 0, sizeof(request));
    request.method = "POST";
    request.http_version = "1.1";
    request.uri = "/haproxy-binding-body-self-test";
    request.client_ip = "192.0.2.10";
    request.client_port = 12345;
    request.server_ip = "198.51.100.20";
    request.server_port = 8080;
    request.headers = headers;
    request.header_count = 3U;
    request.body = body;
    request.body_len = (unsigned int)(sizeof(body) - 1U);
    rc = self_test_eval_request(&request, 0, rules_text, decision);
    if (rc != 0) {
        return rc;
    }
    if (decision != 0 && decision->disruptive != 0 &&
            decision->status == HAPROXY_MODSECURITY_EXPECTED_STATUS &&
            decision->rule_id == 1000002) {
        return haproxy_modsecurity_request_body_limit_self_test(decision);
    }
    if (decision != 0) {
        snprintf(decision->log_message, sizeof(decision->log_message),
            "expected request-body disruptive status %d and Rule-ID 1000002, got disruptive=%d status=%d rule_id=%d",
            HAPROXY_MODSECURITY_EXPECTED_STATUS, decision->disruptive,
            decision->status, decision->rule_id);
    }
    return 1;
}

int haproxy_modsecurity_crs_sqli_self_test(
        const char *crs_preamble_file,
        haproxy_modsecurity_decision *decision) {
    haproxy_modsecurity_decision pass_decision;
    int rc;

    rc = self_test_crs_eval(
        "/?id=1%20UNION%20SELECT%20password%20FROM%20users",
        crs_preamble_file, decision);
    if (rc != 0) {
        return rc;
    }
    if (decision == 0 || decision->disruptive == 0 ||
            decision->status != HAPROXY_MODSECURITY_EXPECTED_STATUS) {
        if (decision != 0) {
            snprintf(decision->log_message, sizeof(decision->log_message),
                "expected CRS disruptive status %d, got disruptive=%d status=%d",
                HAPROXY_MODSECURITY_EXPECTED_STATUS,
                decision->disruptive, decision->status);
        }
        return 1;
    }

    rc = self_test_crs_eval("/diagnostic.txt", crs_preamble_file, &pass_decision);
    if (rc != 0) {
        if (decision != 0) {
            copy_message(decision->log_message, sizeof(decision->log_message),
                pass_decision.log_message);
        }
        return rc;
    }
    if (pass_decision.disruptive != 0) {
        if (decision != 0) {
            snprintf(decision->log_message, sizeof(decision->log_message),
                "expected CRS pass probe to be non-disruptive, got status=%d",
                pass_decision.status);
        }
        return 1;
    }
    return 0;
}
