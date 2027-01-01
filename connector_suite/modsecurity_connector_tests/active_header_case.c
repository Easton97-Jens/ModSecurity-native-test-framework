/* Deterministic header length boundaries selected individually by the active inventory. */
#include "msconnector/limits.h"
#include "msconnector/resource_limits.h"
#include <stdint.h>
#include <string.h>

int main(int argc, char **argv) {
    static char value[MSCONNECTOR_MAX_HEADER_VALUE_LENGTH + 1U];
    msconnector_resource_limits limits;

    if (argc != 2) { return 2; }
    memset(value, 'v', sizeof(value));
    msconnector_resource_limits_init(&limits);
    if (strcmp(argv[1], "valid-length") == 0) {
        /* The longest value passes and one byte more does not. */
        msconnector_header header = {"X-Case", 6U, value, MSCONNECTOR_MAX_HEADER_VALUE_LENGTH};
        const int longest = msconnector_resource_limits_headers_ok(&header, 1U, &limits);

        header.value_size += 1U;
        return longest == 1 && msconnector_resource_limits_headers_ok(&header, 1U, &limits) == 0 ? 0 : 1;
    }
    if (strcmp(argv[1], "duplicate-length") == 0) {
        /* Every repetition of a header counts toward the total. */
        const msconnector_header headers[] = {
            {"Content-Length", 14U, "42", 2U},
            {"content-length", 14U, "42", 2U}
        };
        int fits;

        limits.max_total_header_bytes = 32U;
        fits = msconnector_resource_limits_headers_ok(headers, 2U, &limits);
        limits.max_total_header_bytes = 31U;
        return fits == 1 && msconnector_resource_limits_headers_ok(headers, 2U, &limits) == 0 ? 0 : 1;
    }
    if (strcmp(argv[1], "overflow-length") == 0) {
        /* A size close to SIZE_MAX must not wrap the running total. */
        const msconnector_header headers[] = {
            {"X-First", 7U, "1", 1U},
            {"X-Second", 8U, value, SIZE_MAX}
        };
        return msconnector_resource_limits_headers_ok(headers, 2U, &limits) == 0 ? 0 : 1;
    }
    return 2;
}
