#include "msconnector/headers.h"
#include "msconnector/log_sanitize.h"
#include "msconnector/resource_limits.h"

#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#define FUZZ_INPUT_LIMIT 8192U

static void require_control(int condition) {
    if (!condition) {
        abort();
    }
}

static void require_no_log_controls(const char *value, size_t value_size) {
    for (size_t index = 0; index < value_size; ++index) {
        const unsigned char character = (unsigned char)value[index];
        require_control(character >= 32U && character != 127U);
    }
}

static void verify_header_limit_controls(void) {
    static const char name[] = "content-length";
    static const char value[] = "123";
    const msconnector_header valid_header[] = {
        {name, sizeof(name) - 1U, value, sizeof(value) - 1U},
    };
    const msconnector_header empty_name[] = {
        {name, 0U, value, sizeof(value) - 1U},
    };
    const msconnector_header missing_value[] = {
        {name, sizeof(name) - 1U, NULL, 1U},
    };
    const msconnector_header huge_value[] = {
        {name, sizeof(name) - 1U, value, SIZE_MAX},
    };
    msconnector_resource_limits limits;
    const char *slice = NULL;
    size_t slice_size = 0U;

    msconnector_resource_limits_init(&limits);
    require_control(msconnector_resource_limits_headers_ok(valid_header, 1U, &limits) == 1);
    require_control(msconnector_resource_limits_headers_ok(empty_name, 1U, &limits) == 0);
    require_control(msconnector_resource_limits_headers_ok(missing_value, 1U, &limits) == 0);
    require_control(msconnector_resource_limits_headers_ok(huge_value, 1U, &limits) == 0);
    require_control(msconnector_headers_find_value_slice(valid_header, 1U, "Content-Length",
        &slice, &slice_size) == 1);
    require_control(slice == value && slice_size == sizeof(value) - 1U);
}

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    static const char empty[] = "";
    static const char content_length_name[] = "content-length";
    const char *bytes;
    const char *second_part;
    size_t first_size;
    msconnector_header headers[2];
    char sanitized[128];
    size_t sanitized_size;
    size_t inspected_size;
    size_t slice_size = 0U;
    const char *slice = NULL;
    msconnector_resource_limits limits;
    int truncated = 0;

    if (size > FUZZ_INPUT_LIMIT) {
        return 0;
    }
    verify_header_limit_controls();

    bytes = size == 0U ? empty : (const char *)data;
    first_size = size / 2U;
    second_part = bytes + first_size;
    headers[0] = (msconnector_header){
        content_length_name,
        sizeof(content_length_name) - 1U,
        bytes,
        first_size,
    };
    headers[1] = (msconnector_header){
        second_part,
        size - first_size,
        bytes,
        first_size,
    };

    msconnector_resource_limits_init(&limits);
    (void)msconnector_resource_limits_headers_ok(headers, 2U, &limits);
    (void)msconnector_headers_are_nul_free(headers, 2U);
    require_control(msconnector_headers_find_value_slice(
        headers, 2U, "Content-Length", &slice, &slice_size) == 1);
    require_control(slice == bytes && slice_size == first_size);

    sanitized_size = msconnector_sanitize_log_message(
        bytes, first_size, sanitized, sizeof(sanitized), &truncated);
    inspected_size = sanitized_size < sizeof(sanitized) - 1U ? sanitized_size : sizeof(sanitized) - 1U;
    require_no_log_controls(sanitized, inspected_size);

    sanitized_size = msconnector_sanitize_log_message(
        second_part, size - first_size, sanitized, sizeof(sanitized), &truncated);
    inspected_size = sanitized_size < sizeof(sanitized) - 1U ? sanitized_size : sizeof(sanitized) - 1U;
    require_no_log_controls(sanitized, inspected_size);
    return 0;
}
