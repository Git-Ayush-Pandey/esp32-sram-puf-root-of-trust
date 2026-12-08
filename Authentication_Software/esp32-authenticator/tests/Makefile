CC ?= clang
CFLAGS = -Wall -Wextra -Werror -std=c11 -O2 -I.. -I../main -I../puf -I../crypto -I../protocol -I../pairing

FW_SRCS = \
	../main/auth_state_machine.c \
	../puf/puf_capture.c \
	../puf/selected_region.c \
	../puf/helper_data.c \
	../puf/key_reconstruction.c \
	../crypto/p256_portable.c \
	../crypto/idp_signature_verify.c \
	../crypto/host_signature_verify.c \
	../crypto/device_sign.c \
	../crypto/secure_zeroize.c \
	../protocol/serial_frame.c \
	../protocol/cbor_min.c \
	../protocol/message_schema.c \
	../protocol/command_parser.c \
	../pairing/pairing_state.c \
	../pairing/host_key_registry.c

BUILD_DIR = ../build

all: $(BUILD_DIR)/esp32_sim $(BUILD_DIR)/test_protocol $(BUILD_DIR)/test_crypto_vectors $(BUILD_DIR)/test_puf_reconstruction

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BUILD_DIR)/esp32_sim: ../sim/esp32_sim.c $(FW_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS) -o $@ ../sim/esp32_sim.c $(FW_SRCS)

$(BUILD_DIR)/test_protocol: test_protocol.c $(FW_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS) -o $@ test_protocol.c $(FW_SRCS)

$(BUILD_DIR)/test_crypto_vectors: test_crypto_vectors.c $(FW_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS) -o $@ test_crypto_vectors.c $(FW_SRCS)

$(BUILD_DIR)/test_puf_reconstruction: test_puf_reconstruction.c $(FW_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS) -o $@ test_puf_reconstruction.c $(FW_SRCS)

test: all
	$(BUILD_DIR)/test_protocol
	$(BUILD_DIR)/test_crypto_vectors
	$(BUILD_DIR)/test_puf_reconstruction

clean:
	rm -rf $(BUILD_DIR)
