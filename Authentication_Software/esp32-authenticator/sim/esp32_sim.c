/*
 * Host-compiled Virtual ESP32-D0WDQ6 Simulator linking the real C firmware modules
 * (protocol, PUF fuzzy extractor, ECDSA P-256, pairing, and auth_state_machine)
 * over a POSIX PTY so the Python Local Authenticator communicates over real serial framing.
 */
#include "../main/auth_state_machine.h"
#include "../puf/puf.h"
#include "../pairing/pairing_state.h"
#include "../protocol/serial_frame.h"

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <termios.h>
#include <unistd.h>

#ifdef __APPLE__
#include <util.h>
#else
#include <pty.h>
#endif

static int hex_to_bytes(const char *hex, uint8_t *out, size_t expected_len) {
    if (!hex || strlen(hex) != expected_len * 2) return -1;
    for (size_t i = 0; i < expected_len; i++) {
        unsigned int val = 0;
        if (sscanf(hex + i * 2, "%02x", &val) != 1) return -1;
        out[i] = (uint8_t)val;
    }
    return 0;
}

static int read_exact(int fd, uint8_t *buf, size_t n) {
    size_t got = 0;
    while (got < n) {
        ssize_t r = read(fd, buf + got, n - got);
        if (r < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (r == 0) return -1;
        got += (size_t)r;
    }
    return 0;
}

static int write_exact(int fd, const uint8_t *buf, size_t n) {
    size_t sent = 0;
    while (sent < n) {
        ssize_t w = write(fd, buf + sent, n - sent);
        if (w < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        sent += (size_t)w;
    }
    return 0;
}

static char s_env_path[512] = {0};
static int s_persist_enabled = 0;
static uint8_t s_sim_sram_ref[BTP3_PUF_SRAM_BYTES] = {0};
static uint8_t s_sim_noise_mask[BTP3_PUF_SRAM_BYTES] = {0};
static uint8_t s_sim_secret[BTP3_PUF_SECRET_BYTES] = {0};
static int s_sim_has_secret = 0;
static uint32_t s_sim_loaded_counter = 0;

static void write_hex_field(FILE *fp, const char *key, const uint8_t *buf, size_t len) {
    fprintf(fp, "%s=", key);
    for (size_t i = 0; i < len; i++) {
        fprintf(fp, "%02x", buf[i]);
    }
    fputc('\n', fp);
}

static void persist_sim_state_file(void) {
    if (!s_persist_enabled || !s_env_path[0]) return;
    char tmp_path[528];
    if (snprintf(tmp_path, sizeof(tmp_path), "%s.tmp", s_env_path) >= (int)sizeof(tmp_path)) return;
    FILE *fp = fopen(tmp_path, "w");
    if (!fp) return;

    const char *cred = btp3_auth_get_credential_id();
    const btp3_host_slot_t *hslot = btp3_host_registry_first_active();
    const btp3_idp_key_slot_t *islot = btp3_idp_registry_first_active();
    btp3_puf_helper_record_t helper;
    int has_helper = (btp3_helper_data_load(&helper) == 0 && helper.valid);

    fprintf(fp, "credential_id=%s\n", cred ? cred : "cred_esp32_unprovisioned");
    if (hslot) {
        fprintf(fp, "host_key_id=%s\n", hslot->host_key_id);
        write_hex_field(fp, "host_pub_hex", hslot->host_pub65, 65);
    }
    if (islot) {
        fprintf(fp, "idp_kid=%s\n", islot->kid);
        write_hex_field(fp, "idp_pub_hex", islot->idp_pub65, 65);
    }
    write_hex_field(fp, "sram_ref_hex", s_sim_sram_ref, BTP3_PUF_SRAM_BYTES);
    write_hex_field(fp, "noise_mask_hex", s_sim_noise_mask, BTP3_PUF_SRAM_BYTES);
    if (s_sim_has_secret) {
        write_hex_field(fp, "secret_hex", s_sim_secret, BTP3_PUF_SECRET_BYTES);
    }
    if (has_helper) {
        fprintf(fp, "helper_version=%u\n", (unsigned)helper.version);
        fprintf(fp, "helper_key_ver=%u\n", (unsigned)helper.key_version);
        fprintf(fp, "helper_crc32=%08x\n", (unsigned)helper.helper_crc32);
        write_hex_field(fp, "helper_data_hex", helper.helper_data, BTP3_PUF_SRAM_BYTES);
        write_hex_field(fp, "expected_pub_hex", helper.expected_device_pub65, 65);
    }
    fprintf(fp, "counter=%u\n", (unsigned)btp3_auth_get_counter());
    fclose(fp);
    (void)rename(tmp_path, s_env_path);
}

/* Simple line-oriented config file: key=value */
static int load_sim_provision_file(const char *path) {
    FILE *fp = fopen(path, "r");
    if (!fp) return -1;

    char cred_id[64] = {0};
    char host_kid[64] = {0};
    char idp_kid[64] = {0};
    uint8_t sram_ref[BTP3_PUF_SRAM_BYTES] = {0};
    uint8_t noise_mask[BTP3_PUF_SRAM_BYTES] = {0};
    uint8_t secret[BTP3_PUF_SECRET_BYTES] = {0};
    uint8_t host_pub[65] = {0};
    uint8_t idp_pub[65] = {0};
    btp3_puf_helper_record_t helper;
    memset(&helper, 0, sizeof(helper));
    int has_helper_data = 0, has_expected_pub = 0, has_helper_crc = 0;
    uint32_t helper_ver = 1, helper_kver = 1, helper_crc = 0;
    uint32_t loaded_counter = 0;
    int has_sram = 0, has_secret = 0, has_host = 0, has_idp = 0;

    char line[2048];
    while (fgets(line, sizeof(line), fp)) {
        size_t l = strlen(line);
        while (l > 0 && (line[l - 1] == '\n' || line[l - 1] == '\r')) line[--l] = '\0';
        char *eq = strchr(line, '=');
        if (!eq) continue;
        *eq = '\0';
        const char *k = line;
        const char *v = eq + 1;
        if (strcmp(k, "credential_id") == 0) {
            strncpy(cred_id, v, sizeof(cred_id) - 1);
        } else if (strcmp(k, "host_key_id") == 0) {
            strncpy(host_kid, v, sizeof(host_kid) - 1);
        } else if (strcmp(k, "idp_kid") == 0) {
            strncpy(idp_kid, v, sizeof(idp_kid) - 1);
        } else if (strcmp(k, "sram_ref_hex") == 0) {
            if (hex_to_bytes(v, sram_ref, BTP3_PUF_SRAM_BYTES) == 0) has_sram = 1;
        } else if (strcmp(k, "noise_mask_hex") == 0) {
            hex_to_bytes(v, noise_mask, BTP3_PUF_SRAM_BYTES);
        } else if (strcmp(k, "secret_hex") == 0) {
            if (hex_to_bytes(v, secret, BTP3_PUF_SECRET_BYTES) == 0) has_secret = 1;
        } else if (strcmp(k, "host_pub_hex") == 0) {
            if (hex_to_bytes(v, host_pub, 65) == 0) has_host = 1;
        } else if (strcmp(k, "idp_pub_hex") == 0) {
            if (hex_to_bytes(v, idp_pub, 65) == 0) has_idp = 1;
        } else if (strcmp(k, "helper_version") == 0) {
            helper_ver = (uint32_t)strtoul(v, NULL, 10);
        } else if (strcmp(k, "helper_key_ver") == 0) {
            helper_kver = (uint32_t)strtoul(v, NULL, 10);
        } else if (strcmp(k, "helper_crc32") == 0) {
            if (sscanf(v, "%x", &helper_crc) == 1) has_helper_crc = 1;
        } else if (strcmp(k, "helper_data_hex") == 0) {
            if (hex_to_bytes(v, helper.helper_data, BTP3_PUF_SRAM_BYTES) == 0) has_helper_data = 1;
        } else if (strcmp(k, "expected_pub_hex") == 0) {
            if (hex_to_bytes(v, helper.expected_device_pub65, 65) == 0) has_expected_pub = 1;
        } else if (strcmp(k, "counter") == 0) {
            loaded_counter = (uint32_t)strtoul(v, NULL, 10);
        }
    }
    fclose(fp);

    if (!cred_id[0] || !has_sram) return -1;

    strncpy(s_env_path, path, sizeof(s_env_path) - 1);
    memcpy(s_sim_sram_ref, sram_ref, sizeof(s_sim_sram_ref));
    memcpy(s_sim_noise_mask, noise_mask, sizeof(s_sim_noise_mask));
    s_sim_has_secret = has_secret;
    if (has_secret) {
        memcpy(s_sim_secret, secret, sizeof(s_sim_secret));
    }
    s_sim_loaded_counter = loaded_counter;

    btp3_auth_init(cred_id);
    btp3_auth_set_counter(loaded_counter);
    btp3_puf_sim_set_reference_sram(sram_ref);
    btp3_puf_sim_set_noise_mask(noise_mask);

    int has_saved_helper = (has_helper_data && has_expected_pub && has_helper_crc);
    if (has_saved_helper) {
        helper.version = (uint8_t)helper_ver;
        helper.key_version = helper_kver;
        helper.helper_crc32 = helper_crc;
        helper.valid = 1;
        if (btp3_helper_data_verify_crc(&helper) && btp3_helper_data_store(&helper) == 0) {
            if (has_host && has_idp && host_kid[0] && idp_kid[0]) {
                btp3_pairing_begin(host_kid);
                btp3_pairing_commit(host_kid, host_pub, idp_pub, idp_kid);
            }
            return 0;
        }
    }

    if (strcmp(cred_id, "cred_esp32_unprovisioned") == 0 && !has_secret) {
        return 0;
    }
    if (!has_secret) return -1;

    if (btp3_puf_enroll(sram_ref, secret, (const uint8_t *)cred_id, strlen(cred_id), 1, &helper) != 0) {
        return -1;
    }
    btp3_helper_data_store(&helper);

    if (has_host && has_idp && host_kid[0] && idp_kid[0]) {
        btp3_pairing_begin(host_kid);
        btp3_pairing_commit(host_kid, host_pub, idp_pub, idp_kid);
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <provision.env> [--stdio] [--counter N] [--persist]\n", argv[0]);
        return 1;
    }
    if (load_sim_provision_file(argv[1]) != 0) {
        fprintf(stderr, "Failed to load provision file: %s\n", argv[1]);
        return 1;
    }

    int use_stdio = 0;
    for (int i = 2; i < argc; i++) {
        if (strcmp(argv[i], "--stdio") == 0) {
            use_stdio = 1;
        } else if (strcmp(argv[i], "--persist") == 0) {
            s_persist_enabled = 1;
        } else if (strcmp(argv[i], "--counter") == 0 && i + 1 < argc) {
            unsigned long c = strtoul(argv[++i], NULL, 10);
            if ((uint32_t)c > btp3_auth_get_counter()) {
                btp3_auth_set_counter((uint32_t)c);
            }
        }
    }
    int in_fd = STDIN_FILENO;
    int out_fd = STDOUT_FILENO;
    int master_fd = -1, slave_fd = -1;

    if (!use_stdio) {
        char slave_name[128];
        if (openpty(&master_fd, &slave_fd, slave_name, NULL, NULL) != 0) {
            perror("openpty");
            return 1;
        }
        struct termios tio;
        if (tcgetattr(slave_fd, &tio) == 0) {
            cfmakeraw(&tio);
            tcsetattr(slave_fd, TCSANOW, &tio);
        }
        in_fd = master_fd;
        out_fd = master_fd;
        printf("PTY_PORT=%s\n", slave_name);
        fflush(stdout);
    }

    uint8_t rx_buf[BTP3_FRAME_HEADER_SIZE + BTP3_MAX_PAYLOAD_LEN + BTP3_FRAME_TRAILER_SIZE];
    uint8_t tx_buf[BTP3_FRAME_HEADER_SIZE + BTP3_MAX_PAYLOAD_LEN + BTP3_FRAME_TRAILER_SIZE];

    while (1) {
        uint8_t b = 0;
        int synced = 0;
        while (!synced) {
            if (read_exact(in_fd, &b, 1) != 0) goto loop_exit;
            while (b == BTP3_FRAME_MAGIC_0) {
                if (read_exact(in_fd, &b, 1) != 0) goto loop_exit;
                if (b == BTP3_FRAME_MAGIC_1) {
                    synced = 1;
                    break;
                }
            }
        }

        rx_buf[0] = BTP3_FRAME_MAGIC_0;
        rx_buf[1] = BTP3_FRAME_MAGIC_1;
        if (read_exact(in_fd, rx_buf + 2, BTP3_FRAME_HEADER_SIZE - 2) != 0) break;
        uint16_t plen = (uint16_t)(((uint16_t)rx_buf[8] << 8) | rx_buf[9]);
        if (plen > BTP3_MAX_PAYLOAD_LEN) continue;
        size_t need = (size_t)plen + BTP3_FRAME_TRAILER_SIZE;
        if (read_exact(in_fd, rx_buf + BTP3_FRAME_HEADER_SIZE, need) != 0) break;

        btp3_serial_frame_t frame;
        if (btp3_decode_frame(rx_buf, BTP3_FRAME_HEADER_SIZE + need, &frame) != 0) continue;

        size_t tx_len = 0;
        if (btp3_auth_handle_frame(&frame, tx_buf, sizeof(tx_buf), &tx_len) == 0) {
            int is_err_resp = (tx_len >= 4u && tx_buf[3] == BTP3_MSG_ERROR_RESP);
            if (!is_err_resp && frame.msg_type == BTP3_MSG_ENROLL_REQ) {
                s_sim_has_secret = 0;
            }
            if (!is_err_resp &&
                (frame.msg_type == BTP3_MSG_ENROLL_REQ ||
                 frame.msg_type == BTP3_MSG_PAIR_COMMIT_REQ ||
                 frame.msg_type == BTP3_MSG_REVOKE_PAIRING_REQ ||
                 frame.msg_type == BTP3_MSG_AUTH_REQUEST)) {
                persist_sim_state_file();
            }
            if (write_exact(out_fd, tx_buf, tx_len) != 0) break;
        }
    }
loop_exit:

    if (master_fd >= 0) close(master_fd);
    if (slave_fd >= 0) close(slave_fd);
    return 0;
}
