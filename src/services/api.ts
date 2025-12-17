import { supabase } from "@/integrations/supabase/client";

export interface RegistrationData {
  firstName?: string;
  lastName?: string;
  email?: string;
  country?: string;
  phone?: string;
  address?: string;
  preferences?: string[];
  frequency?: "daily" | "weekly" | "monthly";
}

export interface ApiError {
  message: string;
  status?: number;
}

export const registerUser = async (data: RegistrationData): Promise<void> => {
  try {
    const { data: responseData, error } = await supabase.functions.invoke(
      'register-user',
      {
        body: data,
      }
    );

    if (error) {
      throw {
        message: error.message || 'Registration failed. Please try again.',
        status: 500,
      } as ApiError;
    }

    if (responseData?.error) {
      throw {
        message: responseData.message || 'Registration failed. Please try again.',
        status: 400,
      } as ApiError;
    }

    return responseData;
  } catch (error) {
    if ((error as ApiError).status) {
      throw error;
    }
    
    throw {
      message: 'Unable to connect to server. Please check your connection and try again.',
      status: 0,
    } as ApiError;
  }
};
