import tensorflow as tf

tensor = tf.constant([[]])
dataset = tf.data.Dataset.from_tensor_slices(tensor)
first_batch = next(iter(dataset.take(1)))
print(first_batch.device)